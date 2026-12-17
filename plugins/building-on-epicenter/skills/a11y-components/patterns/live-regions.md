# Live regions and dynamic content

Pattern for communicating dynamic events to screen readers — validation errors, chat messages, timer milestones, shared multiplayer state, round transitions, status updates — without yanking sighted users away from what they were doing.

**In this file:** When to use · When *not* to · The core pattern (two rules) · Why each rule exists · Decide: announce or move focus? · Common Forio scenarios (validation, chat, timers, editor pattern, consensus, status, round transitions) · The announcer utility · Common mistakes · Testing checklist.

## When to use this pattern

Something changes on the page that a sighted user can see passively (a number updates, a banner appears, another player acts) but a screen-reader user would otherwise miss because their attention is elsewhere. Examples:

- A form submission fails validation and the error appears below the field.
- A new chat message arrives in a team discussion.
- A round timer reaches a meaningful threshold (e.g., "1 minute remaining").
- A teammate (acting as editor) updates a shared value in a multiplayer sim.
- A teammate submits to or withdraws from a consensus barrier.
- A save state, connection state, or session status changes.
- A round transitions to a new phase.

## When NOT to use this pattern

- **The user's context fundamentally changed and they need to act on the new content.** Don't just announce — move focus. A new round with new controls, a confirmation dialog opening, a fatal error requiring action: these warrant focus management, not just a polite whisper. See the decision framework below.
- **The change is purely cosmetic.** Hover state, animation, decorative transitions — no announcement needed.
- **The user can read the change inline as part of their current task.** If they're filling in a field and the helper text updates contextually, screen readers will pick that up through their normal navigation. Don't double up.
- **The update is so frequent it would create announcement spam.** A ticker updating every second cannot be announced every second — debounce, threshold, or batch the updates (e.g., announce only when crossing meaningful boundaries).

## The core pattern

ARIA live regions are HTML elements with `aria-live`, `role="status"`, `role="alert"`, or `role="log"` whose content changes trigger an announcement when a screen reader is running. Most live regions in our work are **inline**: a container that visually shows the changing content *and* is the live region itself. The user sees the change and hears it announced from the same source.

Two non-negotiable rules govern all live regions:

1. **The live region container must be in the DOM before its content changes.** Screen readers register live regions they observe at the time the element enters the DOM. A container that mounts together with its content is often missed.
2. **The content change must be a genuine change, not just a re-render.** Setting the same text twice typically produces no second announcement.

The simplest correct usage:

```tsx
// ✅ Container is always mounted; content changes inside it.
<div role="alert">
  {error && <p>{error}</p>}
</div>
```

(For a *field* error specifically, keep the live region separate from the `aria-describedby` target rather than combining them on one node — see the "Validation errors" section below and `components/text-input.md`.)

```tsx
// ❌ Container mounts together with content — screen reader may miss it.
{error && <div role="alert"><p>{error}</p></div>}
```

`role="alert"` is implicitly `aria-live="assertive"` and `aria-atomic="true"`. `role="status"` is implicitly `aria-live="polite"` and `aria-atomic="true"`. `role="log"` is implicitly `aria-live="polite"` and `aria-atomic="false"`; it doesn't set `aria-relevant`, so it inherits the default `"additions text"` — new entries are announced when appended, and the existing log isn't re-read on each change (that's governed by `aria-atomic`, not `aria-relevant`).

Use these built-in roles when they match the semantics. Reach for raw `aria-live` only when you need something they don't cover.

## Why each rule exists

### Mount the container before content changes

Screen readers register live regions they observe at the time the region enters the DOM. If a container mounts simultaneously with its content (`{error && <div role="alert">{error}</div>}`), the screen reader often misses the mount event and never sees the announcement. The fix is to always render the container and conditionally render the content inside it.

### Choose `polite` vs `assertive` carefully

`polite` queues the announcement until the screen reader finishes its current speech. `assertive` interrupts — though how reliably it preempts varies across NVDA/JAWS and verbosity settings, so don't depend on a hard interrupt for anything safety-critical (move focus for that). Use polite for almost everything — status changes, non-blocking errors, completed actions, peer updates. Use assertive only when the user genuinely needs to stop and process the new information immediately: fatal errors, time-critical events, blocking validation issues. Overusing assertive feels like constant interruption to real screen-reader users.

### Use `aria-atomic="true"` for short, self-contained messages

`aria-atomic="true"` tells the screen reader to read the entire region's content on every change. This matters when the live region contains a short message that's meaningful as a whole ("Score: 47") rather than an append-only stream where you only want new entries read. The `alert`, `status`, and timer roles default to `aria-atomic="true"`; `log` defaults to `aria-atomic="false"` because logs are append-only.

### Repeat announcements need a content change

Screen readers fire announcements on content *change*, not content presence. If a user submits the same invalid form twice, setting `error` to the same string both times produces only the first announcement. For repeat-announcement cases, either briefly clear the content before re-setting it, or use the announcer utility at the end of this file.

## Decision framework: announce or move focus?

Get this wrong and the experience is either disorienting (focus moved when it shouldn't have) or invisible (focus didn't move when it should have).

**Move focus** when:
- The user's context fundamentally changed and they need to act on new content. (A new round with new controls. A dialog opening. A new step of a flow.)
- The element they were focused on is about to be unmounted or removed.
- The expected next action is on a specific new element.

**Announce only** when:
- The change is informational, not actionable. The user's current task continues.
- The user might want to know about it but shouldn't be pulled away. (Timer threshold reached. A peer submitted their answer. A score updated.)
- The change is small and the user can choose to investigate when convenient.

**Both** when a major transition happens (move focus) *and* there's important supplementary information that needs to be communicated (announce).

When in doubt, think about what a sighted user would do — would they need to navigate to the new content, or would they just notice it and continue? Mirror that decision for screen-reader users.

## Common Forio scenarios

### Validation errors

The cleanest setup keeps the `aria-describedby` target and the live region as two separate elements — a persistent (non-live) error-text element that `aria-describedby` points at, plus a separate visually-hidden `role="alert"` region that announces the error when it appears — and toggles `aria-invalid` in sync. (Putting `role="alert"` on the describedby target itself double-announces in NVDA/JAWS; see the field-error pattern in `components/text-input.md`.)

```tsx
const EmailField = () => {
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');

  const handleBlur = () => {
    if (email && !isValidEmail(email)) {
      setError('Please enter a valid email address.');
    } else {
      setError('');
    }
  };

  return (
    <div>
      <label htmlFor="email">Email</label>
      <input
        type="email"
        id="email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        onBlur={handleBlur}
        aria-describedby="email-error"
        aria-invalid={!!error}
      />
      {/* Persistent error text — the aria-describedby target (not a live region). */}
      <p id="email-error">{error}</p>
      {/* Separate, visually-hidden live region announces the error on blur. */}
      <div role="alert" className={styles.srOnly}>{error}</div>
    </div>
  );
};
```

`aria-invalid={!!error}` is what tells the screen reader the field is currently in an invalid state when the user re-focuses it later. Without it, the error is announced once but the field doesn't communicate its ongoing invalid state.

For multiple errors on a form (e.g., submission errors that flag several fields at once), prefer a single error summary at the top of the form using `role="alert"` and move focus to it on submit. Per-field `aria-invalid` and `aria-describedby` still apply.

### Chat messages — two separate concerns

A team chat has two distinct events that need announcing differently:

**1. The chat log itself.** As new messages append, they should be announced — but the existing log shouldn't be re-read every time. `role="log"` is built for exactly this:

```tsx
<div role="log" aria-label="Team chat">
  {messages.map((m) => (
    <p key={m.id}>
      <strong>{m.author}:</strong> {m.text}
    </p>
  ))}
</div>
```

`role="log"` is implicitly polite and `aria-atomic="false"`, so new messages are announced when appended but the existing log isn't re-read each time. The container needs an accessible name (`aria-label="Team chat"`) so screen-reader users know what they're hearing from.

**2. Notification that a new message arrived while the user wasn't looking.** When the chat panel is collapsed, minimized, or off-screen, the user needs a separate signal — typically a polite announcement and a visible badge:

```tsx
const ChatPanel = ({ isOpen, unreadCount }: ChatPanelProps) => {
  const previousUnread = useRef(unreadCount);
  const [notification, setNotification] = useState('');

  useEffect(() => {
    if (!isOpen && unreadCount > previousUnread.current) {
      const newCount = unreadCount - previousUnread.current;
      setNotification(
        newCount === 1
          ? 'New chat message.'
          : `${newCount} new chat messages.`
      );
    }
    previousUnread.current = unreadCount;
  }, [isOpen, unreadCount]);

  return (
    <>
      <div role="status">{notification}</div>
      {/* …chat panel… */}
    </>
  );
};
```

Note the deliberate split: the log handles announcements while the user is actively watching the chat; the notification region handles the "you missed something" case. If you tried to use one mechanism for both, you'd either spam the user when they're already in the chat, or fail to notify them when they're not.

### Timer announcements

A timer that updates every second cannot be a live region — the screen reader would talk constantly. Render the visible countdown without `aria-live`, and announce only at meaningful thresholds:

```tsx
const RoundTimer = ({ secondsRemaining }: { secondsRemaining: number }) => {
  const announce = useAnnounce();
  const announcedRef = useRef<Set<number>>(new Set());

  useEffect(() => {
    // Announce at 5 min, 1 min, 30s, 10s — but only once per threshold.
    const thresholds: { at: number; label: string }[] = [
      { at: 300, label: '5 minutes remaining.' },
      { at: 60, label: '1 minute remaining.' },
      { at: 30, label: '30 seconds remaining.' },
      { at: 10, label: '10 seconds remaining.' },
    ];

    for (const t of thresholds) {
      if (secondsRemaining <= t.at && !announcedRef.current.has(t.at)) {
        announcedRef.current.add(t.at);
        announce(t.label);
      }
    }
  }, [secondsRemaining]);

  return (
    <div className={styles.timer} aria-label="Time remaining">
      {formatTime(secondsRemaining)}
    </div>
  );
};
```

The visible timer has an `aria-label` but no `aria-live` — a screen-reader user can still navigate to it and have it read on demand, but it doesn't auto-announce. The `useEffect` handles threshold announcements via the announcer utility (covered at the end of this file).

The `announcedRef` set prevents re-announcement if `secondsRemaining` fluctuates around a threshold (e.g., due to clock drift, pausing, or React strict-mode double-effect runs).

### Editor pattern — non-editors watching changes

Many multiplayer sims use an editor pattern: one teammate is designated as the editor and is the only one who can modify shared values in the run. Other teammates see the editor's changes flow through their UI in real time (typically via React Query invalidation when the run's metadata or variables update). See the `become-editor` branch of `dev-base-build` for a working reference.

Non-editors need their UI to announce two distinct events:

**1. The editor changed a value.** Whoever happens to be looking away from the screen needs to know what changed.

**2. The editor role itself changed.** "Someone else is now the editor" is meaningful state that affects what teammates can do.

```tsx
const PriceField = () => {
  const session = useGuardedSession();
  const { data: run } = useSuspenseQuery(RunQuery.byWorld({ session, worldKey }));
  const { data: variables } = useSuspenseQuery(RunQuery.variables({ runKey: run.runKey }));
  const { data: metadata } = useSuspenseQuery(RunQuery.metadata({ runKey: run.runKey }));
  const { data: world } = useSuspenseQuery(WorldQuery.bySessionPerEpisode({ session, episode }));

  const currentPrice = variables.Price[step];
  const playerIsEditor = metadata.editor === session.userKey;
  const editor = world.assignments.find((a) => a.user.userKey === metadata.editor);
  const editorName = editor?.user.displayName ?? 'Someone else';

  const previousPrice = useRef(currentPrice);
  const previousEditor = useRef(metadata.editor);
  const [statusMessage, setStatusMessage] = useState('');

  useEffect(() => {
    // Don't announce your own changes when you are the editor.
    if (playerIsEditor) {
      previousPrice.current = currentPrice;
      previousEditor.current = metadata.editor;
      return;
    }

    if (metadata.editor !== previousEditor.current) {
      setStatusMessage(
        metadata.editor
          ? `${editorName} is now the editor.`
          : 'No one is the editor.'
      );
    } else if (currentPrice !== previousPrice.current) {
      setStatusMessage(`${editorName} set the price to ${formatDollar(currentPrice)}.`);
    }

    previousPrice.current = currentPrice;
    previousEditor.current = metadata.editor;
  }, [currentPrice, metadata.editor, playerIsEditor, editorName]);

  return (
    <>
      <div role="status" aria-atomic="true">{statusMessage}</div>
      {/* …price input… */}
    </>
  );
};
```

A few decisions worth noting:

- **Suppress announcements when you are the editor.** You don't need a screen reader telling you what you just did. Skip the announcement and update the refs so when you stop being the editor, the next "real" change is detected correctly.
- **Commit-based vs continuous updates** depend on the sim. In the base-build example the editor's input updates the variable on every keystroke (continuous); other sims use a commit-on-submit pattern. If the editor's changes are continuous, debounce the announcement so it fires after a pause (500ms-1s of silence is a reasonable trigger) rather than on every intermediate value. If commit-based, every change is announceable.
- **Multiple shared fields** can each have their own `role="status"` region near the field, or you can route all editor announcements through a single shared status region near the top of the page.

The general rule for multiplayer announcements: announcements are valuable when they tell the user *something they couldn't otherwise know was happening*. Announcing every keystroke fails the value test — it just adds noise.

### Consensus submissions

A consensus barrier (from `consensusAdapter`) coordinates a group action — every expected role must submit before the barrier triggers. The UI typically shows each teammate's submission state, updating via websocket as the consensus API broadcasts changes. A screen-reader user needs to hear when teammates submit or change their submission status.

```tsx
const ConsensusStatus = ({ barrier }: { barrier: Consensus }) => {
  const session = useGuardedSession();
  const { data: world } = useSuspenseQuery(WorldQuery.bySessionPerEpisode({ session, episode }));

  const previousArrived = useRef<string[]>(barrier.arrivedRoles);
  const [statusMessage, setStatusMessage] = useState('');

  const myRole = world.assignments.find((a) => a.user.userKey === session.userKey)?.role;

  useEffect(() => {
    const previous = new Set(previousArrived.current);
    const current = new Set(barrier.arrivedRoles);

    const newlyArrived = barrier.arrivedRoles.filter((r) => !previous.has(r));
    const newlyDeparted = previousArrived.current.filter((r) => !current.has(r));

    // Don't announce your own actions — you just did them.
    const others = (roles: string[]) => roles.filter((r) => r !== myRole);

    const messages: string[] = [];
    for (const role of others(newlyArrived)) {
      messages.push(`${displayNameForRole(role, world)} submitted.`);
    }
    for (const role of others(newlyDeparted)) {
      messages.push(`${displayNameForRole(role, world)} withdrew their submission.`);
    }

    if (messages.length > 0) {
      setStatusMessage(messages.join(' '));
    }

    previousArrived.current = barrier.arrivedRoles;
  }, [barrier.arrivedRoles, myRole, world]);

  return (
    <>
      <div role="status" aria-atomic="true">{statusMessage}</div>
      <ul className={styles.submissionList} aria-label="Submission status">
        {barrier.expectedRoles.map((role) => {
          const hasArrived = barrier.arrivedRoles.includes(role);
          return (
            <li key={role}>
              <span aria-hidden="true">{hasArrived ? '✓' : '○'}</span>
              {' '}
              {displayNameForRole(role, world)}
              {': '}
              {hasArrived ? 'Submitted' : 'Not yet submitted'}
            </li>
          );
        })}
      </ul>
    </>
  );
};
```

Two things worth flagging in this pattern:

- **The visible list uses text, not just the checkmark icon, to communicate state.** "Submitted" / "Not yet submitted" is the screen-reader-accessible signal; the ✓/○ is `aria-hidden="true"` decoration. This is the "color/icon is never the only carrier of meaning" universal rule applied: a screen-reader user navigating the list still hears each teammate's status without needing to interpret an icon.
- **Batch announcements when multiple changes arrive together.** Websocket updates can deliver several role changes in a single message — the loop above accumulates messages and joins them. Without that, rapid updates can either skip announcements (because the state changes faster than React renders) or fire several in rapid succession.

### Persistent status indicators

A persistent status — connection state, save state, sync state — fits naturally in a `role="status"` element that updates as the state changes:

```tsx
<div role="status" aria-atomic="true">
  {saveState === 'saving' && 'Saving…'}
  {saveState === 'saved' && 'All changes saved.'}
  {saveState === 'error' && 'Could not save changes. Retrying.'}
</div>
```

The visible UI (often a small indicator icon and text) and the announced text come from the same place, so they stay in sync automatically.

### Round transitions

A round transition is usually a *both* case — move focus to the new round's primary content area (so the user is positioned to start working), *and* announce the transition (so they know what just happened):

```tsx
const handleRoundAdvance = (newRound: number) => {
  announce(`Round ${newRound} has started.`, 'assertive');
  // After the new round's DOM has rendered, move focus to its main heading.
  requestAnimationFrame(() => {
    roundHeadingRef.current?.focus();
  });
};
```

The heading needs `tabIndex={-1}` to receive programmatic focus without entering the natural tab order:

```tsx
<h1 ref={roundHeadingRef} tabIndex={-1}>Round {currentRound}</h1>
```

`tabIndex={-1}` is correct here — headings aren't interactive, but they can still receive programmatic focus, which is what's needed to anchor the user's screen-reader position in the new content.

## Fallback: the announcer utility

For dynamic events that don't have a natural visual container — timer threshold announcements, ephemeral messages, programmatic announcements from deep in a callback chain — use a persistently-mounted off-screen announcer.

This is the escape hatch, not the default. Always prefer an inline live region when there's a visible UI element associated with the change. Reach for this when there genuinely isn't one.

```tsx
import {
  createContext, useCallback, useContext, useEffect, useRef, useState,
  type ReactNode,
} from 'react';
import styles from './announcer.module.scss';

type Priority = 'polite' | 'assertive';
type AnnounceFn = (text: string, level?: Priority) => void;

const AnnouncerContext = createContext<AnnounceFn>(() => {});

export const useAnnounce = () => useContext(AnnouncerContext);

export const LiveAnnouncerProvider = ({ children }: { children: ReactNode }) => {
  const [message, setMessage] = useState('');
  const [priority, setPriority] = useState<Priority>('polite');
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);

  useEffect(() => () => clearTimeout(timeoutRef.current), []);

  const announce = useCallback<AnnounceFn>((text, level = 'polite') => {
    // Clear, then re-set on the next tick so the screen reader detects a change
    // even when the new message is identical to the previous one.
    setPriority(level);
    setMessage('');
    clearTimeout(timeoutRef.current);
    timeoutRef.current = setTimeout(() => setMessage(text), 100);
  }, []);

  return (
    <AnnouncerContext.Provider value={announce}>
      {children}
      {/* One region for the whole app. Its element identity never changes —
          only its text — so the screen reader keeps observing the same node. */}
      <div aria-live={priority} aria-atomic="true" className={styles.srOnly}>
        {message}
      </div>
    </AnnouncerContext.Provider>
  );
};
```

The screen-reader-only CSS is standard:

```scss
.srOnly {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  clip-path: inset(50%); // modern equivalent; `clip` is deprecated but kept for legacy support
  white-space: nowrap;
  border: 0;
}
```

(This is the same CSS pattern that would break Dragon if applied to a *form input*. It's fine here because the announcer is non-interactive — Dragon's voice commands don't target it. See `patterns/accessible-hiding.md` for the full framework on when each hiding technique applies.)

Wrap your app once in `<LiveAnnouncerProvider>` so a single region exists for the session lifetime, then call `useAnnounce()` wherever you need to announce. The region is rendered as a **stable element** inside the provider — its identity never changes, only its text — which is what keeps the screen reader observing it. Don't return a region *component* from a hook and re-create it on each message (e.g. a `useCallback` keyed on the message): that remounts the live region on every change and reintroduces the rule-#1 "mounts with its content" bug, so announcements get missed. And don't mount multiple providers — duplicate regions can double-announce.

## Common mistakes

1. **Conditionally rendering the live region container itself.** `{error && <div role="alert">{error}</div>}` won't be announced because the container mounts simultaneously with the content. Render the container always; conditionally render only the content inside.
2. **Using `assertive` for everything.** Creates a constant-interruption experience that makes screen-reader users disable the page. Default to `polite`; reserve `assertive` for genuinely urgent updates.
3. **Making a frequently-updating value a live region.** Timers, counters, and live-shared values that change frequently should NOT have `aria-live`. Announce at meaningful thresholds or commit points instead.
4. **Re-announcing the entire chat log every time a message arrives.** Use `role="log"` — its `aria-atomic="false"` default announces only newly appended entries. Don't put `aria-atomic="true"` on a log.
5. **Moving focus on every change.** Score updates, timer ticks, peer actions — none of these warrant pulling the user away from their current task. Move focus only when the context fundamentally changes.
6. **Announcing without moving focus when the context did change.** The user hears "Round 3 has started" but is still focused on a button from Round 2 that no longer exists. Focus falls to `<body>` and they're lost.
7. **Mounting multiple announcer providers.** Each `<LiveAnnouncerProvider>` renders its own live region; two of them can cause duplicate announcements. Wrap the app once at the root and share the single `announce` via `useAnnounce()`.
8. **Trying to test announcements with DevTools alone.** DevTools can confirm the right attributes are on the element. It cannot tell you whether the screen reader actually announces things, whether it does so at the right time, or whether the announcement is audible above other content. Live regions are one of the genuinely irreducible manual-testing concerns.

## Testing checklist

In addition to the universal checklist in SKILL.md:

- [ ] Inspect the DOM. Is the live region container mounted on initial render (not conditionally rendered together with its content)?
- [ ] With a screen reader running (NVDA on Windows, VoiceOver on macOS), trigger every dynamic event in the component. For each: was something announced?
- [ ] For each announcement: was the priority right? Polite shouldn't interrupt; assertive should. Listen for whether the announcement cut off something else.
- [ ] For repeat events (same error twice, same status twice): is the second event announced, or does the screen reader stay silent?
- [ ] For major transitions (new round, dialog open, step change): did focus move to the right place, *and* was there an announcement of the transition?
- [ ] For background updates (timer ticks, peer actions, score changes): did focus stay put? Are updates throttled or threshold-gated so the screen reader isn't spammed?
- [ ] For multiplayer changes (editor updates, consensus submissions): are your own actions NOT announced back to you? Are teammates' actions announced clearly?
- [ ] For chat-style logs: are new messages announced as they arrive? Is the existing log NOT re-read on each new message?
- [ ] Tab through the page during dynamic updates. Does new content enter a logical tab order? Does focus ever land on `<body>` because the previously-focused element was removed?
- [ ] At 200% browser zoom, are visible live-region UIs (status indicators, error messages, chat) still legible and not clipped?
