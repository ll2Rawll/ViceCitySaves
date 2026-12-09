# BuckMe reserve: research and implementation

Researched and implemented 9 December 2026. ViceCitySaves 0.3.0, based on Save Garage 1.56.0 at `1ce831edcaaba47e45a57733a44b97c83ffeb064`.

## Result

The Money panel now has **BuckMe / Reserve**, a single total-money control accepting whole-dollar amounts from $0 through $50,000,000. It writes checking and pending together. At $50 million, checking contains $2 million and the pending ledger contains **48 payments of exactly $1 million**. It uses the existing BuckMe pending-account format discovered by upstream contributors.

The account must already have its genuine $2 million Premium/Black tier. This feature does not add account tiers, inflate the bank's capacity, write extra spendable stacks, or install a script into the game. The game remains responsible for processing its pending payments.

With a $2 million checking capacity, a $1 million payment fits when checking is **$1 million or less**. This is the capacity condition described by the upstream researcher; it is not a promise of an immediate payment on the same frame as a purchase. A save editor cannot control the running game's polling, mission restrictions, or processing schedule.

## Primary sources and strength of evidence

| Source | What it establishes | Limits |
|---|---|---|
| [Issue #65](https://github.com/NotHGM/save-garage/issues/65), knism99 | Comparison of game-written saves: the pending inventory account, ledger shape, all-or-nothing chunks, and stats that include checking plus pending. | Researcher's observations, not an independently reproduced console test here. |
| [Researcher's explanation](https://github.com/NotHGM/save-garage/issues/65#issuecomment-7312090911) | BuckMe clears a pending chunk when sufficient checking space opens up; explicitly gives $1m for Premium as an example. | Does not specify exact polling time, all platforms, or a 48-payment endurance test. |
| [Merged PR #67](https://github.com/NotHGM/save-garage/pull/67) | Working implementation in upstream 1.40.0: one pending inventory row, chunked ledger, stats synchronization, deterministic identifiers, existing-entry preservation, and synthetic tests. | The PR's initial validation explicitly had no retail PS5 test. |
| [Player-confirmation commit](https://github.com/NotHGM/save-garage/commit/b4a7c2042c913994e9734f0114793b389dfef259) | Upstream maintainer records NexusRisen's PS5 confirmation: money appeared as pending and the game paid it in. The repository describes an unknown-employer payment. | The maintainer says its evidence table is outside the repository. This is a published report of a player test, not a console session observed by us. It does not establish $50m specifically. |
| [Issue #8](https://github.com/NotHGM/save-garage/issues/8) | A phone payment failed despite a high displayed balance. | A displayed number alone does not identify which underlying account rows were spendable. |
| [Issue #19](https://github.com/NotHGM/save-garage/issues/19) and [#26](https://github.com/NotHGM/save-garage/issues/26) | Earlier editors inflated BuckMe's displayed limit with foreign money boxes. | This is distinct from a properly structured pending balance. |
| [Pinned money engine](https://github.com/NotHGM/save-garage/blob/1ce831edcaaba47e45a57733a44b97c83ffeb064/engine/money.py) | Native tier capacities, spendable versus stuck rows, 100-entry pending budget, and the existing experimental larger-chunk option. | Source comments also mention a player unable to queue more than $8.6m; they do not establish that player's account tier or prove $50m works on every setup. We do not treat the larger-chunk experiment as evidence for this feature. |

The conclusion is narrower than “any money above $2m is buggy.” The spendable checking account has a native tier capacity. Old workarounds can put displayed money into unsuitable boxes or extra stacks, sometimes making it unusable or costly for the game to process. **Pending funds use a different account and ledger.** Reusing that system avoids those particular workarounds, although only gameplay testing can establish its behavior on a specific game build.

## Save representation

The inventory account `0x72151ac3` is under `slotid_banks`. Its money is `currency_cash`, stored directly at `slotid_currency` (`0xce548cf5`). An empty supported account may have no money row yet. Setting a reserve adds at most one row for pending funds, subject to the existing inventory-capacity checks.

The same total must be represented in `ScriptBankLedger` (`0x6296c122`), array `$0x92a8e532`. Each active payment has a positive `Delta`, `Balance: -1`, an entry identifier, an owner, and UUID field `$0x1d8ea5ae`. Merely increasing the inventory quantity without writing matching ledger entries would leave money with no matching payments to clear.

The native checking boxes are cumulative:

| Tier | Added capacity | Checking capacity | Upstream default pending chunk |
|---|---:|---:|---:|
| Standard | $15,000 | $15,000 | $7,500 |
| Silver | $85,000 | $100,000 | $50,000 |
| Gold | $400,000 | $500,000 | $250,000 |
| Black / Premium | $1,500,000 | $2,000,000 | $1,000,000 |

The new control checks for all four native boxes exactly once, capacities that have not been inflated, a matching pending account, readable checking history, and a consistent checking stat. It does not infer eligibility merely from the displayed balance. Earlier tiers retain the inherited individual money controls, but cannot use this exact $1m-payment reserve mode.

`moneyownednowbank` (fallback stat 262) and `moneyownednow` (274) include pending money. The existing engine finds the stat names where available and updates their mirrors alongside inventory and the latest checking-ledger balance. These counters can therefore correctly show $50m even though only $2m is immediately in checking. Wallet cash, savings and unrelated sections are separate.

## Exact custom amounts

Every queued payment must be exactly $1 million. A non-round chosen total therefore leaves its fractional-million part in checking, rather than adding a smaller final payment.

For a whole-dollar total `T`:

```text
payments = max(0, floor((T - 1,000,001) / 1,000,000))
pending  = payments × 1,000,000
checking = T - pending
```

| Chosen total | Checking now | Pending payments |
|---:|---:|---:|
| $0 | $0 | None |
| $1,000,000 | $1,000,000 | None |
| $2,000,000 | $2,000,000 | None |
| $2,000,001 | $1,000,001 | 1 × $1,000,000 |
| $7,350,000 | $1,350,000 | 6 × $1,000,000 |
| $25,000,000 | $2,000,000 | 23 × $1,000,000 |
| $50,000,000 | $2,000,000 | 48 × $1,000,000 |

For totals above $2m, initial checking is strictly above $1m and at most $2m. There is no full $1m of free space immediately after loading, so the preset does not intentionally begin with a payment already able to fit. If the player spends past $1m, the next payment fits; it need not make checking exactly $2m. For example, $900,000 plus a $1m payment becomes $1,900,000. Large expenditures and game processing may allow more than one payment to clear. Future income can also change the balances; this feature is a finite reserve, not an unlimited refill or permanent runtime balance lock.

## Implementation and safeguards

- One `money` operation carries `reserveTotal` and the observed `pendingValue` on the bank row. The backend derives the split itself and expands the request into checking and pending edits in memory. The original save remains the source of truth.
- Integer validation rejects booleans, decimals, negative amounts, and totals above $50m. Invalid values are refused rather than silently capped.
- Both original balances are checked. A stale or modified request cannot update only one side of the reserve.
- A reserve cannot be combined with another bank/pending operation or experimental stack/repair flags. Wallet and other unrelated edits can still be saved alongside it.
- Existing active payments are preserved verbatim when already exactly $1m and more are appended. Uneven payments are regrouped when the user selects a reserve total, including when the pending total has not changed. The UI explains that this replaces and regroups existing pending money, rather than adding the chosen total on top.
- Completed transaction history is retained. If history plus the requested reserve cannot fit the existing 100-entry budget, the operation is refused with a smaller-total suggestion. New identifiers are above the existing maximum across all three bank ledgers. UUIDs are deterministic for reproducible output.
- The inherited inventory, container, autosave-size, local-file and export checks still apply. Existing excess checking stacks are emptied by the normal bank writer; this feature creates none.
- Copy edits recomputes the atomic reserve against each destination save. It skips an unsupported destination with a reason instead of silently converting $1m chunks into a different payment scheme.
- The new card shows the total, available amount, waiting amount and payment count before staging. Choosing “Use this total” stages one operation; “Save edits” performs the existing save workflow. “Use separate balances” removes the reserve operation. Other money fields stay available. Screen-reader output explains the allocation, controls are keyboard accessible, and the new card has no looping animation.

## Validation completed

The focused engine regression run passed **106 tests**, including the new reserve tests and existing pending, large-pending, bank, cash, edit-order, saved-edit, API-guard, stash/ammo, interface-contract and fork-protection tests. The reserve cases cover the bounds, irregular amounts, exactly $1m entries, inventory growth, checking capacity, mirrored stats, ledger balance, deterministic output, repeated application, history preservation, an existing uneven queue, destination-tier handling, and stale/conflicting/malformed requests.

`tools/check_vicecity_reserve.py` imported a generated Premium-tier JSAV through the real local app, used its Money UI, saved from a 390px viewport, reloaded, exported, and parsed the downloaded bytes. It verified **$2m checking + $48m pending, 48 active $1m ledger entries, and both total counters at $50m**. The original fixture was unchanged. Invalid input, custom $7.35m, undo, six widths (320–1440px), reduced motion and absence of JavaScript errors were also checked.

On a small synthetic fixture, 20 local patches had a median duration of approximately **2.8ms**. The $50m transformation grew the file from 28,272 to 41,984 bytes, an increase of 13,712 bytes. This measures editor overhead on that fixture; it says nothing about in-game frame time or the size headroom in a player's autosave.

No physical console, player save, credentials or game process was available for this validation. Synthetic transforms and a browser export prove what bytes the editor produces; they cannot prove that a particular game build pays all 48 entries, the time between payments, or persistence after many in-game save/load cycles. The UI states that the $50m preset itself is not console-verified.

## Remaining game verification

For a future real-game validation, use an expendable manual slot and its untouched original. Record the game build and platform. Check that $50m loads as $2m available plus $48m pending, that ordinary shop and phone purchases work, that pending remains while checking is above $1m, and that a $1m entry clears once enough room exists. Record the actual delay and whether a game event is needed. Save, quit, reload and repeat through several payments; include an irregular chosen total and a purchase that leaves checking below $1m. Eventually check reserve exhaustion. Compare the returned save's inventory, ledger and counters against the expected remaining funds.

Until those observations exist, the implementation is complete as a save-editing feature with explicit limits on its gameplay evidence.
