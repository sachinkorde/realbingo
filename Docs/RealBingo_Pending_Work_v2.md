# Real Bingo — Pending Work, Revision 2

**Date:** 3 December 2026
**Supersedes:** the earlier "Pending Work — PRD vs Current Build" report
**Scope:** full re-audit of the Unity client and the Laravel backend against the PRD (19 topics + 14 admin parts). Payment gateway / crypto (Mudrex, USDT, TRON) is still excluded, as agreed.

## How to read this

Every item keeps the number it had in the last report, so the two documents line up side by side. The **Was** column is the status in the last report; the **Now** column is what the code says today.

| Status | Meaning |
|---|---|
| **DONE** | Working, and it was already working at the last report. |
| **DONE (new)** | **Completed since the last report.** This is the new work. |
| **CODE READY** | The code is finished and tested, but one Unity scene reference or one audio file is still to be plugged in. Minutes of work each, not days. |
| **PARTLY** | Real progress, still short of what the PRD asks. The note says what is left. |
| **TODO** | Not started. |

## Headline

- **52 items were completed since the last report** — 42 in the Unity client, 10 in the backend.
- **8 more are code-complete** and only need a scene reference or a sound file.
- Overall completion is now roughly **57%**, against about 40% at the last report.

### The three biggest wins since the last report

1. **The Joker is live, end to end.** The 11th chip, the 11th betting slot, the J wedge on the wheel, the 20x payout, the J-Pool house wallet and the hourly J gating all exist and are covered by backend tests. This was called out last time as a "big change" and it is done.
2. **The whole animation and VFX layer is in.** Parabolic chip flight, smoke dissolve, firework win reveal, gold coin cascade for a J win, wheel zoom, 7-segment countdown, heartbeat pulse and the crimson screen-edge strobe. The effects are drawn from procedurally generated sprites and run through a pooled renderer with a hard on-screen cap, so no new art was needed and low-end phones stay safe.
3. **Haptics, localization, Settings, Help / How to Play / FAQ and the notification centre all shipped.** The audio *system* is complete too — ducking, pitch-tracked spin friction, accelerating countdown ticks, the random voice-over picker. What is missing there is the **sound files**, not the code.

### Where the work still is

The shape of the remaining work has changed. Last time the biggest frontend job was "audio / VFX / haptics, about 50 items". The engineering for that is now done; what remains is a **sound asset library** — roughly 34 clips to record or license (18 win lines, 16 loss lines, a jackpot fanfare, a gong, an iron-gate lock, a coin cascade, a few dissolve and snap sounds). That is a procurement job, not a coding job, and it can run in parallel with everything else.

The backend picture is unchanged in its essentials: the **MLM and commission engine (Topics 14-15)** is still the single largest piece of unbuilt work, followed by **Demo Mode (Topic 9)**, the **transactions passbook (Topic 13)**, the **wallet limits and frozen-balance rules (Topic 12)** and the **admin control room (Topic 17)**. Nothing in the new work conflicts with any of it — the per-round profit split now written on every round is in fact the exact hook the 55/15/20/5/5 commission cascade will attach to.

## Summary

| | Backend | Frontend | Total |
|---|---|---|---|
| DONE (already working last time) | 23 | 18 | 41 |
| **DONE — new since last report** | **10** | **42** | **52** |
| CODE READY (needs wiring or an asset) | 0 | 8 | 8 |
| PARTLY done | 26 | 21 | 47 |
| TODO | 60 | 8 | 68 |
| **Total items tracked** | **119** | **97** | **216** |

---

# Part A — Backend (Laravel)

### A1. Authentication — PRD Topic 4

| # | Requirement | Was | Now | Note |
|---|---|---|---|---|
| 1 | Login with username + password | UPDATE | **DONE (new)** | /login now accepts username, mobile or email. users.username column added. |
| 2 | Username uniqueness check (live) | TODO | **DONE (new)** | GET /check-username is live; the app shows available / taken under the field. |
| 3 | OTP 4 or 6 digit (admin toggle) | UPDATE | **DONE (new)** | otp_digits setting, editable in the admin Settings screen; OtpService honours 4 or 6. |
| 4 | 60-second resend timer | UPDATE | **PARTLY** | App enforces it. Server still only has a 6-per-minute throttle, not a per-number 60s rule. |
| 5 | Terms checkbox (18+) mandatory | TODO | **TODO** | register still accepts a signup with no terms field. |
| 6 | Auto-referral from install link | TODO | **PARTLY** | register links the parent from an agent id (referral code / username / mobile). Deferred deep-link capture on install still missing. |
| 7 | Store device ID at signup | TODO | **TODO** | No column, no capture. |
| 8 | Single-session (new login kills old token) | TODO | **TODO** | logout-all exists, but a new login does not revoke older tokens. |
| 9 | JWT | UPDATE | **PARTLY** | Still Laravel Sanctum — equivalent and revocable. Needs a yes from the client. |
| 10 | Forgot password 3-step flow | DONE | **DONE** | Working. |
| 11 | SMS provider for OTP | TODO | **TODO** | OtpService still writes the code to the log. OTP_DEBUG_EXPOSE must be off before real players. |

### A2. Game Engine — PRD Topics 5, 8, 10

| # | Requirement | Was | Now | Note |
|---|---|---|---|---|
| 12 | 60s round = 55s bet + 5s spin | DONE | **DONE** | config/game.php: 60 / 55 / 5. |
| 13 | Joker (J) slot — 11th option | TODO | **DONE (new)** | numbers = 11. Bets accept the key "j". rounds.winning_is_j records a J round. |
| 14 | Joker pays 20x, numbers pay 9x | TODO | **DONE (new)** | j_multiplier = 20 and payout_multiplier = 9, both applied in settlement. |
| 15 | Round ID generation | DONE | **DONE** | Clock-aligned slot_no. |
| 16 | Auto-commit bets at 0 seconds | TODO | **TODO** | The app locks the board at 0s but does not submit. No server-side auto-commit. |
| 17 | Balance check on every chip tap | UPDATE | **PARTLY** | Still checked only at submit. |
| 18 | Mid-round join (sync timer) | DONE | **DONE** | GET /server-time plus round/current. |
| 19 | Disconnect Phase 1 = discard bets | DONE | **DONE** |  |
| 20 | Disconnect Phase 2 = still settled | DONE | **DONE** |  |
| 21 | 3 result algorithms (Mode 1/2/3) | TODO | **PARTLY** | Mode 1 (lowest liability) is live. J gating with an hourly cap and a random 2-5 round delay covers most of Mode 2. Mode 3 (highest player count) not built. Mode 1's tie-break uses the round seed, not maximum unique players as the PRD asks. |
| 22 | Hourly flags for Mode 2 & 3 | TODO | **PARTLY** | j_hour_key / j_hour_count give the hourly J counter. No Mode 3 flag. |
| 23 | Manual result injection (admin) | TODO | **TODO** |  |

### A3. Wallet & Limits — PRD Topic 12

| # | Requirement | Was | Now | Note |
|---|---|---|---|---|
| 24 | Withdraw max 50,000 per request | TODO | **TODO** | Still no maximum. |
| 25 | Withdraw min 500 | UPDATE | **PARTLY** | Still min 1. |
| 26 | Transfer min 100 | UPDATE | **PARTLY** | transfer_min still 10. |
| 27 | Transfer — no daily maximum | UPDATE | **PARTLY** | The 50,000/day cap is still in place. PRD says unlimited. |
| 28 | 4-digit Transaction PIN for transfers | TODO | **TODO** |  |
| 29 | frozen_balance (pending withdrawals) | TODO | **TODO** | A withdrawal request still debits the wallet immediately. |
| 30 | Block all outbound if balance <= 0 | TODO | **TODO** |  |
| 31 | DECIMAL(18,4) instead of (18,2) | TODO | **TODO** | Every money column is still DECIMAL(18,2). Touches the BCMath and number_format call sites. |
| 32 | Anti-self transfer | DONE | **DONE** |  |
| 33 | Recipient name shown before sending | DONE | **DONE** | transfer/lookup. |
| 34 | Row locking (no race conditions) | DONE | **DONE** | SELECT ... FOR UPDATE inside transactions. |
| 35 | Split balance: playable / withdrawable | TODO | **TODO** | Single balance. |

### A4. Transactions Passbook — PRD Topic 13

| # | Requirement | Was | Now | Note |
|---|---|---|---|---|
| 36 | GET /transactions endpoint | TODO | **TODO** | Data is in the ledger; still no API. |
| 37 | 4 types only (Add/Withdraw/Sent/Received) | TODO | **TODO** |  |
| 38 | Filter tabs (All/Added/Withdrawn/Transfers) | TODO | **TODO** |  |
| 39 | Pagination 20 per page | TODO | **TODO** |  |
| 40 | Show counterparty name or masked mobile | UPDATE | **PARTLY** | Masking helper exists, no endpoint to serve it. |
| 41 | Status badges (Success/Pending/Failed) | UPDATE | **PARTLY** | Status data exists, no endpoint. |

### A5. Pre-Launch Demo Mode — PRD Topic 9

| # | Requirement | Was | Now | Note |
|---|---|---|---|---|
| 42 | "Pre-Launch Demo Mode" system flag | TODO | **TODO** |  |
| 43 | 1,00,000 demo points on signup | TODO | **TODO** |  |
| 44 | Demo points non-withdrawable | TODO | **TODO** |  |
| 45 | Auto-refill 10,000 when balance = 0 | TODO | **TODO** |  |
| 46 | 10,000 user cap tracker | TODO | **TODO** |  |
| 47 | Admin "Go Live" button | TODO | **TODO** |  |
| 48 | On Go Live: wipe demo, give 100 real points | TODO | **TODO** |  |
| 49 | Wagering rule (bet 100 before withdraw) | TODO | **TODO** |  |

### A6. MLM & Commission — PRD Topics 14, 15 (still the biggest item)

| # | Requirement | Was | Now | Note |
|---|---|---|---|---|
| 50 | 4-tier hierarchy table | TODO | **TODO** | Entire subsystem still to build. |
| 51 | Roles: Master Agent / Super Master / Pro / Star / Player | TODO | **TODO** |  |
| 52 | Commission split 55/15/20/5/5 on every round | TODO | **TODO** | Per-round profit is already split between the J-Pool and admin treasury, so the hook point exists. |
| 53 | Slippage to admin when upline missing | TODO | **TODO** |  |
| 54 | Negative balance for agents | TODO | **TODO** |  |
| 55 | Auto debt recovery from future commissions | TODO | **TODO** |  |
| 56 | Block withdrawal while negative | TODO | **TODO** |  |
| 57 | Single-use referral tokens | TODO | **TODO** |  |
| 58 | Referral link tied to a mobile number | TODO | **TODO** |  |
| 59 | Master Agent creation from admin panel | TODO | **TODO** |  |
| 60 | Device fingerprint anti-fraud | TODO | **TODO** |  |
| 61 | Strip 100-pt bonus on duplicate device | TODO | **TODO** |  |
| 62 | 100 non-withdrawable points per referral | UPDATE | **PARTLY** | Still a flat bonus on first deposit. It is now editable from the admin Settings screen. |
| 63 | Anti-cyclic tree check | TODO | **TODO** |  |
| 64 | Deferred deep linking (Firebase/Branch) | TODO | **TODO** |  |

### A7. Content & Settings — PRD Topics 3, 16

| # | Requirement | Was | Now | Note |
|---|---|---|---|---|
| 65 | Multi-language (5-6 Indian languages) | TODO | **PARTLY** | Client engine shipped: 24 languages declared, English / Hindi / Marathi fully translated. 2-3 more translation columns needed to meet the PRD. No server-side content API. |
| 66 | Store user language preference | TODO | **PARTLY** | Saved on the device. No server column, so it does not follow the player to a new phone. |
| 67 | How to Play content API (admin editable) | TODO | **PARTLY** | The screen is built and localized in the app, with local text. Admin-editable API still missing. |
| 68 | FAQ content API + 4 video URLs | TODO | **PARTLY** | FAQ screen and accordion are built with local text. No API, no video URLs. |
| 69 | Change password from settings | DONE | **DONE** |  |
| 70 | Avatar upload | DONE | **DONE** |  |
| 71 | Role badge in profile | TODO | **TODO** | Needs the MLM tiers first. |

### A8. Admin Panel — PRD Topic 17 (14 parts)

| # | Requirement | Was | Now | Note |
|---|---|---|---|---|
| 72 | User directory + search/filter | DONE | **DONE** |  |
| 73 | Block/suspend user + kill session | UPDATE | **PARTLY** | Status can be changed; it does not revoke the player's token. |
| 74 | KYC verify/reject | DONE | **DONE** |  |
| 75 | Deposit approve (credits wallet) | DONE | **DONE** |  |
| 76 | Withdrawal approve/reject + refund | DONE | **DONE** |  |
| 77 | App release upload | DONE | **DONE** |  |
| 78 | Settings (referral bonus etc.) | DONE | **DONE** | Now also OTP digits and the J-pool controls. |
| 79 | Sub-admin roles + permissions | DONE | **DONE** |  |
| 80 | Live round monitor (real-time) | TODO | **TODO** | Rounds and Bets tables exist, but no live control room. |
| 81 | Live bet pool per number | TODO | **TODO** |  |
| 82 | Editable multipliers (9x / 20x) | TODO | **PARTLY** | 9x is configurable by env. 20x is hardcoded. Neither is editable in the admin UI. |
| 83 | Editable round timers | TODO | **PARTLY** | Configurable by env only, not from the panel. |
| 84 | Mass broadcast notifications | TODO | **TODO** | The app side (feed + badge) is now ready to receive them. |
| 85 | Algorithm mode control panel | TODO | **PARTLY** | Admin Settings now tunes J behaviour: pool %, max per hour, delay range. No Mode 1/2/3 lock. |
| 86 | Manual result injection + PIN | TODO | **TODO** |  |
| 87 | MLM tree visualiser | TODO | **TODO** |  |
| 88 | Commission dashboards | TODO | **PARTLY** | House Wallets resource plus the per-round admin-profit / J-pool split give house revenue visibility. Agent commission dashboards need the MLM engine. |
| 89 | Negative balance directory | TODO | **TODO** |  |
| 90 | Manual balance credit/debit + PIN | TODO | **PARTLY** | Wallet rows are editable in the panel. No PIN, no mandatory audit note. |
| 91 | Emergency freeze game loop | TODO | **TODO** |  |
| 92 | Force void round (refund all) | TODO | **TODO** |  |
| 93 | Round history + which mode decided it | UPDATE | **PARTLY** | Rounds now store winning_is_j, j_pool_contribution, admin_profit_amount and the seed. Still no "which mode decided it" field. |
| 94 | Immutable admin audit log | TODO | **PARTLY** | wallet_transactions and house_wallet_transactions are append-only ledgers. No admin action log yet. |
| 95 | Device fingerprint blacklist/whitelist | TODO | **TODO** |  |
| 96 | Manual uplink override | TODO | **TODO** |  |
| 97 | OTP/SMS gateway config screen | TODO | **TODO** | OTP digit count is configurable; gateway credentials are not. |
| 98 | Audio/VFX asset upload + config | TODO | **TODO** |  |

### A9. Security — PRD Topic 18

| # | Requirement | Was | Now | Note |
|---|---|---|---|---|
| 99 | Row-level locking | DONE | **DONE** |  |
| 100 | Decimal (not float) money | DONE | **DONE** | Still needs the 4-decimal upgrade (item 31). |
| 101 | OTP rate limit: 3 per 15 min | UPDATE | **PARTLY** | Currently 6 per minute. |
| 102 | 3 wrong attempts -> 30 min lockout | TODO | **PARTLY** | otp_max_attempts is 5 and there is no lockout window. |
| 103 | Late bet rejection after 0s | DONE | **DONE** |  |
| 104 | Single-session enforcement | TODO | **TODO** |  |
| 105 | Device fingerprinting | TODO | **TODO** |  |
| 106 | Anti-cyclic MLM check | TODO | **TODO** |  |

### A10. Infrastructure — PRD Topic 19

| # | Requirement | Was | Now | Note |
|---|---|---|---|---|
| 107 | Force update / min version gate | DONE | **DONE** |  |
| 108 | Auto DB migrations on deploy | DONE | **DONE** |  |
| 109 | Daily backup 04:00 UTC + encryption | TODO | **TODO** |  |
| 110 | Hourly ledger backup | TODO | **TODO** |  |
| 111 | WebSockets | TODO | **TODO** | We use clock-sync REST. See the decision note at the end. |
| 112 | Redis cache | TODO | **TODO** | Redis is configured as an available driver but is not used for sessions or single-login. |
| 113 | Dual-node + load balancer | TODO | **TODO** |  |
| 114 | Node.js/Go stack | TODO | **TODO** | We are Laravel. Needs a yes from the client. |

### A11. Built since the last report, not on the old list

| # | Requirement | Was | Now | Note |
|---|---|---|---|---|
| N1 | J-Pool and Admin Profit house wallets, with an append-only house ledger | - | **DONE (new)** | Every round's profit is split and recorded. This is the hook the 55/15/20/5/5 commission engine will plug into. |
| N2 | Per-round profit tracking on the rounds table | - | **DONE (new)** | winning_is_j, j_pool_contribution, admin_profit_amount. |
| N3 | Admin resources for House Wallets, Rounds, Bets and Settings | - | **DONE (new)** |  |
| N4 | Automated feature tests for the game engine and J-pool betting | - | **DONE (new)** | Settlement, payout maths and J gating are covered by tests. |
| N5 | GET /server-time clock-sync endpoint | - | **DONE (new)** | Public, unauthenticated, one call per app start. |

---

# Part B — Frontend (Unity)

### B1. Onboarding — PRD Topics 2, 3, 4

| # | Requirement | Was | Now | Note |
|---|---|---|---|---|
| 1 | Splash with logo + game name | DONE | **DONE** |  |
| 2 | Language selection popup (first launch only) | TODO | **DONE (new)** | Shown once, gated on the saved choice; present in both scenes. |
| 3 | Language change only from Settings | TODO | **DONE (new)** | Language row in the Settings modal, 7 slots. |
| 4 | Sign In / Sign Up tabs | DONE | **DONE** |  |
| 5 | Username field on login | TODO | **DONE (new)** | The login field now reads "Username / Mobile No." and the server accepts either. |
| 6 | Show/hide password eye toggle | DONE | **DONE** |  |
| 7 | 2-page registration flow | UPDATE | **PARTLY** | Still one page. |
| 8 | Page 1: mobile + OTP + 60s timer | DONE | **DONE** |  |
| 9 | Page 2: username + password + terms | TODO | **PARTLY** | Username with live availability and confirm-password are in place. The 18+ terms checkbox is missing and the form is not split in two. |
| 10 | Remove manual referral field | UPDATE | **TODO** | The Referral Code field is still in the register form. |
| 11 | Deep link capture on install | TODO | **TODO** | Needs the Firebase or Branch SDK. |

### B2. Game Screen Layout — PRD Topic 5

| # | Requirement | Was | Now | Note |
|---|---|---|---|---|
| 12 | Wallet menu (top-left) with 3 options | DONE | **DONE** |  |
| 13 | Odometer rolling balance (5-7 digits) | TODO | **CODE READY** | OdometerCounter is written: staggered digit roll, tick sound, micro-haptics. It is not attached to the wallet label yet, so the balance still updates as plain text. |
| 14 | Last 10 results — slide from right | UPDATE | **DONE (new)** | New result slides in from the right and pushes the row left. |
| 15 | "NEW" tag / blink 2 seconds | TODO | **CODE READY** | The 2-second highlight flash works. The NEW badge object is not assigned. |
| 16 | 11 chips in 5-1-5 layout | UPDATE | **DONE (new)** | 11 chips in the scene, including the central J chip. |
| 17 | J chip with neon rotating border | TODO | **CODE READY** | NeonBorder component is written but not attached to the J chip. |
| 18 | Chip glow + floating when selected | TODO | **DONE (new)** | Glow pulse and Y-axis bob on the selected chip. |
| 19 | Chips dim after bet placed | TODO | **DONE (new)** |  |
| 20 | 11 betting slots (5-1-5) with J | UPDATE | **DONE (new)** | Slots 0-9 plus J (internally 10), sent to the server as "j". |
| 21 | Counter box above each slot | DONE | **DONE** |  |
| 22 | Chip flies in parabolic arc | TODO | **DONE (new)** | Arc, spin and instant text conversion on impact. No chip stacking left behind. |
| 23 | Repeat button | DONE | **DONE** |  |
| 24 | Undo + fade out + woosh | UPDATE | **PARTLY** | Smoke poof and fade are done. The woosh sound asset is still missing. |
| 25 | OK button | DONE | **DONE** |  |
| 26 | Cancel + smoke effect + trash sound | UPDATE | **PARTLY** | Global smoke dissolve across all slots is done. The trash sound asset is missing. |
| 27 | Total Bet display | DONE | **DONE** |  |
| 28 | Winning announcement panel | UPDATE | **DONE (new)** | Firework burst with the amount reveal. |
| 29 | Joker win = screen-wide coin shower | TODO | **DONE (new)** | Gold coin cascade, pooled and capped for low-end phones. |
| 30 | Notification bell + dropdown | UPDATE | **DONE (new)** | Feed persists between sessions, unread badge, and an on/off switch in Settings. |
| 31 | Mute/unmute toggle | DONE | **DONE** |  |
| 32 | Hamburger menu | DONE | **DONE** |  |
| 33 | 3D roulette wheel with Joker slot | UPDATE | **DONE (new)** | J wedge on the wheel, matched by name so the result can never land one wedge out. |
| 34 | Wheel scale-up during spin | TODO | **DONE (new)** | 1.2x zoom in at spin start, eased back out on stop. |
| 35 | Joker stop = neon flash | TODO | **CODE READY** | Winner-pocket blink is coded; the per-wedge highlight objects are not assigned. |
| 36 | Digital 7-segment countdown | UPDATE | **DONE (new)** | digital-7 font is in use on the timer. |
| 37 | 3-2-1 heartbeat pulse + red border | TODO | **DONE (new)** | Heartbeat font scaling plus a crimson screen-edge strobe in the final 3 seconds. |

### B3. Animations & VFX — PRD Topic 6

| # | Requirement | Was | Now | Note |
|---|---|---|---|---|
| 38 | Selected chip floating/bobbing | TODO | **DONE (new)** |  |
| 39 | J slot rotating neon outline | TODO | **CODE READY** | Component written, not attached. |
| 40 | 7-segment font (flip/roll prohibited) | TODO | **DONE (new)** |  |
| 41 | Urgency pulse final 3 seconds | TODO | **DONE (new)** |  |
| 42 | Red screen-edge strobe | TODO | **DONE (new)** |  |
| 43 | Parabolic chip flight | TODO | **DONE (new)** |  |
| 44 | Chip -> instant text conversion | TODO | **DONE (new)** | Chip dissolves in 0.12s on impact; nothing lingers. |
| 45 | Smoke dissolve (Undo/Cancel) | TODO | **DONE (new)** |  |
| 46 | Wheel ease-in/ease-out physics | UPDATE | **DONE** |  |
| 47 | Winner pocket neon blink | TODO | **CODE READY** | Needs the wedge highlight objects. |
| 48 | Results shift array animation | TODO | **DONE (new)** |  |
| 49 | Firework + amount reveal | TODO | **DONE (new)** |  |
| 50 | Gold coin cascade (Joker) | TODO | **DONE (new)** |  |
| 51 | Odometer digit rolling | TODO | **CODE READY** | Needs the component on the wallet label. |

### B4. Audio & Haptics — PRD Topic 7

| # | Requirement | Was | Now | Note |
|---|---|---|---|---|
| 52 | 18 win voice-overs (random) | TODO | **PARTLY** | VoiceOverManager with no-repeat random selection is ready. 0 of 18 clips supplied. |
| 53 | 16 loss voice-overs (random) | TODO | **PARTLY** | Same system. 0 of 16 clips supplied. |
| 54 | "Jackpot!" hardcoded for J win | TODO | **PARTLY** | The call is wired to the J result. The clip is missing. |
| 55 | OK = iron gate lock SFX + haptic | TODO | **PARTLY** | Sharp metallic haptic strike fires on OK. The iron-gate sound asset is missing. |
| 56 | Menu/nav = keyboard click + micro haptic | TODO | **DONE (new)** | Click sound plus a micro haptic on every button, installed automatically. |
| 57 | Casino BGM loop | UPDATE | **DONE** | Separate loops for the login and game scenes. |
| 58 | BGM dips 50% during spin | TODO | **DONE (new)** | Ducks at spin start, restores after the reveal. |
| 59 | Chip select pip + vibration | TODO | **DONE (new)** | ChipSelect clip plus a selection haptic. |
| 60 | Chip landing clatter + haptic | TODO | **DONE (new)** | Drop sound plus a haptic tap at the landing point. |
| 61 | Ticking 10-4s + vibration | TODO | **DONE (new)** | Accelerating tick with a frame vibration per second. |
| 62 | Heartbeat 3-1s + intense vibration | TODO | **PARTLY** | Intense haptic pulse and the visual heartbeat are live. A distinct heartbeat audio clip is missing. |
| 63 | Buzzer/gong at 0s + heavy vibe | TODO | **PARTLY** | Lockdown sound and a single long heavy vibration fire at 0s. The gong asset is a placeholder. |
| 64 | Wheel friction SFX (pitch tracks speed) | TODO | **DONE (new)** | Spin loop pitches from 0.65 to 1.35 with wheel speed and fades on the stop. |
| 65 | Pocket snap "Khata" + double haptic | TODO | **PARTLY** | Double-shot haptic on stop. The snap clip is missing. |
| 66 | Cancel = wind whack + short buzz | TODO | **PARTLY** | Haptic and smoke are done. The wind-whack clip is missing. |
| 67 | Undo = soft woosh + soft tap | TODO | **PARTLY** | Haptic and smoke are done. The woosh clip is missing. |
| 68 | Firework crackle (standard win) | TODO | **PARTLY** | Visual done. The crackle clip is missing. |
| 69 | Trumpet fanfare + 4s rumble (Joker) | TODO | **PARTLY** | The 4-second rumble is wired. Fanfare and coin-rain clips are missing. |
| 70 | Odometer tick + micro-haptic per digit | TODO | **CODE READY** | Built into the odometer component, which is not attached yet. |
| 71 | Low balance = double beep + red strobe | TODO | **DONE (new)** | Error beep, failure haptic and a visual pull to the wallet. |
| 72 | Transaction = cash register "cha-ching" | TODO | **TODO** |  |
| 73 | Disconnect = warning siren | UPDATE | **PARTLY** | Reconnect handling works; the siren asset is missing. |

### B5. Menu Screens — PRD Topic 16

| # | Requirement | Was | Now | Note |
|---|---|---|---|---|
| 74 | Profile view/edit | DONE | **DONE** |  |
| 75 | Avatar upload / preset avatars | UPDATE | **PARTLY** | Upload works. No preset avatar pool. |
| 76 | Role badge display | TODO | **TODO** | Needs the backend tiers. |
| 77 | Refer & Earn screen | DONE | **DONE** |  |
| 78 | Enter recipient mobile before sharing | TODO | **TODO** | PRD wants a mobile-first flow. |
| 79 | WhatsApp / SMS share buttons | UPDATE | **PARTLY** | Generic share sheet. No dedicated WhatsApp and SMS buttons. |
| 80 | My Referrals list | DONE | **DONE** |  |
| 81 | Live commission per downline | TODO | **TODO** | Needs the backend. |
| 82 | How to Play screen + video | UPDATE | **PARTLY** | Screen is built, styled and localized. The video launcher is missing. |
| 83 | FAQ accordion + 4 videos | UPDATE | **PARTLY** | FAQ screen and working accordion are built. The 4 videos are missing. |
| 84 | Settings: language selector | TODO | **DONE (new)** |  |
| 85 | Settings: BGM on/off | UPDATE | **DONE** | Dedicated BGM volume slider, separate from SFX. |
| 86 | Settings: SFX on/off | TODO | **DONE (new)** | Sound switch covers SFX and the announcer. |
| 87 | Settings: haptics on/off | TODO | **DONE (new)** | Separate from sound, as players mute in public but still want to feel the result. |
| 88 | Settings: master volume slider | TODO | **PARTLY** | The slider governs BGM only. Master volume exists in code with no UI. |
| 89 | Transactions passbook screen | TODO | **TODO** | Blocked on the backend endpoint. |
| 90 | Demo mode banner text | TODO | **TODO** |  |
| 91 | Force update popup | DONE | **DONE** |  |

### B6. Built since the last report, not on the old list

| # | Requirement | Was | Now | Note |
|---|---|---|---|---|
| N1 | Help screen with call, email and WhatsApp links | - | **DONE (new)** | This answers PRD contradiction 3: Help now exists as its own screen, separate from FAQ. |
| N2 | Localization engine | - | **DONE (new)** | CSV-driven, no code change to add a language. Devanagari shaping and font fallback, localized dropdowns, 445-row sheet. |
| N3 | Settings modal rebuilt | - | **DONE (new)** | Language row, sound / vibration / notification switches, BGM slider, debounced saves. |
| N4 | Haptic engine | - | **DONE (new)** | 13 patterns, Android waveform and iOS paths, device capability detection, rate limiting, user toggle. |
| N5 | UI VFX engine | - | **DONE (new)** | Pooled images with procedurally generated sprites, so smoke, sparks and coins need no new art and respect a hard on-screen cap. |
| N6 | Notification centre | - | **DONE (new)** | Persisted feed, unread badge, OS permission request, Settings switch. |

---

# Still waiting on the client

Nothing here has changed since the last report. These answers block work that would otherwise have to be redone.

## Contradictions inside the PRD itself

1. **Countdown length.** Topic 5.13 says the timer counts "from 10 to 0 seconds"; Topic 8 says betting lasts 55 seconds. We have built it as 55 seconds total with the urgency treatment on the final 3 — please confirm.
2. **Chip stacking.** Topic 5.5 asks for a chip stacking effect; Topic 6.3 says no chips or stacks may be rendered after impact. We have built Topic 6.3 (chip converts to plain text on landing). Please confirm.
3. **Menu items.** Topic 5.11 lists "Help"; Topic 16 lists "FAQ". **We have now built both as separate screens**, which satisfies either reading. No answer needed unless the client wants one of them removed.
4. **Role naming.** Topic 14 renames "Sub-Master" to "Super Master"; Topic 16 and Admin Part 13 still say "Sub-Master". Which name goes in the database and the UI? This has to be settled before the MLM tables are created.

## Two decisions

1. **Topic 10 would remove provably-fair results.** The result algorithms pick the winner from how players bet (Mode 1: the number with the lowest bets wins), and Mode 1 is now live. Our rounds still carry a secret seed published before betting opens, which is what lets a player verify a result was never changed — the two ideas cannot both be true at once, and the live website currently says results "cannot be influenced by how players bet". The client's own PRD (Admin Panel Part 2) offers a "Pure RNG Mode" that keeps both the code we have and the website claim honest. **Please pick one.**
2. **WebSockets — needed, or assumed?** Our design syncs the clock once and each phone counts down locally: same accuracy, far less server load and mobile data. WebSockets would genuinely help two things — the live bet pool display and real-time commission updates — but they are not needed for the countdown. If WebSockets were simply assumed, confirming that saves weeks.

---

# Recommended order of work

1. **Order the sound assets now.** 34 clips, no dependency on any decision, and they unblock about 20 items that are otherwise finished.
2. **Finish the CODE READY items** (8 of them). Each is one scene reference. Visible polish for very little time.
3. **Settle role naming** (contradiction 4), then build the MLM hierarchy and the commission cascade. It is the largest remaining piece and everything role-related waits behind it.
4. **Transactions passbook** (backend endpoint, then the screen) and the **wallet limits / frozen balance / transaction PIN** rules. Both are self-contained and safe to build whatever the client decides.
5. **Demo Mode and the Go Live migration.**
6. **Admin control room**: live round monitor, bet pool, editable multipliers and timers, broadcast, freeze and void.
7. **Answer the provably-fair question** before any further work on the result algorithms (Mode 3 and manual injection).
