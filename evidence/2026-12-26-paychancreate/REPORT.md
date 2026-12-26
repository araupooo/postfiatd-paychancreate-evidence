# PayChanCreate — source evidence report

Pinned upstream: `postfiatorg/postfiatd` at commit `0085a1ff885d6a446369cf73a4430f75af22be55`. Every line citation below was taken
from a local checkout of that commit with `grep -n` / direct reading; no other source was used for line numbers.

Labels: [FAKTA] is a fact read directly from the pinned source, with its citation (source-proven). [ANALISIS] is modelled inference
about how those facts compose. [ESTIMASI] is a numeric example computed from a stated rule, not a measured value. The accompanying
harness (`harness/model.py`) is synthetic: it does not execute postfiatd, builds and links no upstream code, and observes no ledger.
It mirrors branch order only, with synthetic integer-drop amounts and synthetic reserve parameters. Section A8 separates what is
source-proven, what is only modelled, and what is unproven / not executed. Only the create transactor is in scope: the fund and claim
transactors sharing `PayChan.cpp`, and the `closeChannel` helper they use, are not analysed except where a declaration in the shared
header must be distinguished from this class.

## A1. Format, feature gates, and flags

- [FAKTA] The transaction type is `ttPAYCHAN_CREATE`, numeric type 13, and the macro names the handling class
  `PaymentChannelCreate` (`include/xrpl/protocol/detail/transactions.macro:206`). That name is an alias: the class itself is
  `PayChanCreate` (`src/xrpld/app/tx/detail/PayChan.h:27`), with `using PaymentChannelCreate = PayChanCreate;`
  (`src/xrpld/app/tx/detail/PayChan.h:52`). The macro comment states the type creates a new unidirectional XRP payment channel
  (`include/xrpl/protocol/detail/transactions.macro:202`).
- [FAKTA] The macro entry marks the type `Delegation::delegatable` (`include/xrpl/protocol/detail/transactions.macro:207`), gives it
  amendment `uint256{}` (`include/xrpl/protocol/detail/transactions.macro:208`), and assigns `noPriv`
  (`include/xrpl/protocol/detail/transactions.macro:209`).
- [FAKTA] The type-specific format lists four required fields, `sfDestination`, `sfAmount`, `sfSettleDelay`, and `sfPublicKey`, and
  two optional fields, `sfCancelAfter` and `sfDestinationTag` (`include/xrpl/protocol/detail/transactions.macro:210-217`).
- [FAKTA] Type-specific field codes: `sfDestination` ACCOUNT code 3 (`include/xrpl/protocol/detail/sfields.macro:326`), `sfAmount`
  AMOUNT code 1 (`include/xrpl/protocol/detail/sfields.macro:252`), `sfSettleDelay` UINT32 code 39
  (`include/xrpl/protocol/detail/sfields.macro:107`), `sfPublicKey` VL code 1 (`include/xrpl/protocol/detail/sfields.macro:289`),
  `sfCancelAfter` UINT32 code 36 (`include/xrpl/protocol/detail/sfields.macro:104`), and `sfDestinationTag` UINT32 code 14
  (`include/xrpl/protocol/detail/sfields.macro:80`).
- [FAKTA] The common fields shared by all transaction formats are added to the type-specific fields
  (`src/libxrpl/protocol/TxFormats.cpp:58-60`): required `sfTransactionType`, `sfAccount`, `sfSequence`, `sfFee`, and
  `sfSigningPubKey`, and optional `sfFlags`, `sfSourceTag`, `sfPreviousTxnID`, `sfLastLedgerSequence`, `sfAccountTxnID`,
  `sfOperationLimit`, `sfMemos`, `sfTicketSequence`, `sfTxnSignature`, `sfSigners`, `sfNetworkID`, and `sfDelegate`
  (`src/libxrpl/protocol/TxFormats.cpp:32-50`). `sfSourceTag`, although common, is copied onto the created entry in `doApply` (A4).
- [FAKTA] Common field codes include `sfTransactionType` UINT16 code 2 (`include/xrpl/protocol/detail/sfields.macro:51`), `sfFlags`
  UINT32 code 2, `sfSourceTag` UINT32 code 3, and `sfSequence` UINT32 code 4 (`include/xrpl/protocol/detail/sfields.macro:68-70`),
  `sfNetworkID` UINT32 code 1 (`include/xrpl/protocol/detail/sfields.macro:67`), `sfLastLedgerSequence` UINT32 code 27
  (`include/xrpl/protocol/detail/sfields.macro:95`), `sfOperationLimit` UINT32 code 29
  (`include/xrpl/protocol/detail/sfields.macro:97`), and `sfTicketSequence` UINT32 code 41
  (`include/xrpl/protocol/detail/sfields.macro:109`).
- [FAKTA] Further common codes: `sfPreviousTxnID` UINT256 code 5 (`include/xrpl/protocol/detail/sfields.macro:189`),
  `sfAccountTxnID` UINT256 code 9 (`include/xrpl/protocol/detail/sfields.macro:193`), `sfFee` AMOUNT code 8
  (`include/xrpl/protocol/detail/sfields.macro:259`), `sfSigningPubKey` VL code 3 and `sfTxnSignature` VL code 4
  (`include/xrpl/protocol/detail/sfields.macro:291-292`), `sfAccount` ACCOUNT code 1 and `sfDelegate` ACCOUNT code 12
  (`include/xrpl/protocol/detail/sfields.macro:324`, `include/xrpl/protocol/detail/sfields.macro:335`), `sfSigners` ARRAY code 3
  (`include/xrpl/protocol/detail/sfields.macro:420`), and `sfMemos` ARRAY code 9 (`include/xrpl/protocol/detail/sfields.macro:426`).
- [ANALISIS] There is no channel identifier, balance, expiration, or claim-signature field in this transaction's format: the caller
  names the destination, the amount to sequester, the settle delay, and the claim public key, and the channel identity is derived at
  apply time (A4). Nothing in the format lets the caller choose the channel key directly.
- [FAKTA] Transaction construction applies the type template and may throw (`src/libxrpl/protocol/STTx.cpp:90-94`); a missing
  required field, including any of the four type-specific ones, is therefore rejected before any result code exists.
- [ANALISIS] The harness labels that outcome `format_rejected`; it is a modelling label, not a TER from the source.
- [FAKTA] There is no feature gate for this type. The amendment slot is `uint256{}`
  (`include/xrpl/protocol/detail/transactions.macro:208`); the feature map is built from that slot
  (`src/libxrpl/protocol/Permissions.cpp:29-36`), and `getTxFeature` returns no feature when the stored value is `uint256{}`
  (`src/libxrpl/protocol/Permissions.cpp:158-160`). Generic preflight returns `temDISABLED` only when a feature exists and is not
  enabled (`src/xrpld/app/tx/detail/Transactor.h:416-420`), so that return cannot fire for this type.
- [FAKTA] The class defines no `checkExtraFeatures` override: its header declares only the constructor, `makeTxConsequences`,
  `getFlagsMask`, `preflight`, `preclaim`, and `doApply` (`src/xrpld/app/tx/detail/PayChan.h:27-50`). The
  `checkExtraFeatures` declaration later in the same header belongs to `PayChanClaim`, not to this class
  (`src/xrpld/app/tx/detail/PayChan.h:82-92`). The base implementation returning `true` therefore applies
  (`src/xrpld/app/tx/detail/Transactor.h:375-379`), and there is no second feature gate specific to this type. Generic preflight
  order is feature, extra features, `preflight1`, the transactor's own `preflight`, `preflight2`, then `preflightSigValidated`
  (`src/xrpld/app/tx/detail/Transactor.h:416-434`).
- [ANALISIS] The absent type gate does not mean the create path is amendment-free: six fix/feature references inside its own
  functions change behaviour by amendment state (flag mask, two destination checks, expiry, entry sequence field, recipient
  directory). Each is cited where it fires below; none of them can produce `temDISABLED` for this type.
- [FAKTA] Unlike a base-mask transactor, this class does override `getFlagsMask` (`src/xrpld/app/tx/detail/PayChan.h:39-40`): it
  returns `tfUniversalMask` when `fix1543` is enabled and `0` otherwise, with the comment that 0 means "Allow any flags"
  (`src/xrpld/app/tx/detail/PayChan.cpp:178-183`). `fix1543` is declared as a fix amendment
  (`include/xrpl/protocol/detail/features.macro:121`).
- [FAKTA] `tfUniversal` is `tfFullyCanonicalSig | tfInnerBatchTxn` and `tfUniversalMask` is `~tfUniversal`
  (`include/xrpl/protocol/TxFlags.h:60-63`). Generic `preflight0` returns `temINVALID_FLAG` when `ctx.tx.getFlags() & flagMask` is
  nonzero (`src/xrpld/app/tx/detail/Transactor.cpp:87-93`).
- [ESTIMASI] `tfUniversal` evaluates to `0xC0000000`, so with `fix1543` enabled the mask evaluates to `0x3FFFFFFF` and flags
  `0x00000001`, `0x20000000`, and `0xFFFFFFFF` intersect it, while `0x00000000`, `0x80000000`, `0x40000000`, and `0xC0000000` do
  not. With `fix1543` disabled the mask is 0, so no flag value intersects it.
- [FAKTA] Two generic checks still apply regardless of that mask: `preflight1` returns `temINVALID_FLAG` when `tfInnerBatchTxn` is
  set but `featureBatch` is not enabled (`src/xrpld/app/tx/detail/Transactor.cpp:234-235`), and returns `temMALFORMED` when
  `sfTicketSequence` is present but `featureTicketBatch` is not enabled (`src/xrpld/app/tx/detail/Transactor.cpp:168-172`).
- [ANALISIS] The inner-batch check is therefore the one flag outcome that survives `fix1543` being off; the harness models it and
  does not model the ticket-field check (A8).
- [FAKTA] The class uses the `Custom` consequences factory (`src/xrpld/app/tx/detail/PayChan.h:30`), and
  `makeTxConsequences` builds the consequences from the transaction and `ctx.tx[sfAmount].xrp()`
  (`src/xrpld/app/tx/detail/PayChan.cpp:172-176`), so the sequestered amount is part of the declared consequences, not only the fee.
- [FAKTA] `noPriv` is privilege value `0x0000`, meaning the transaction can perform none of the enumerated privileged operations
  (`src/xrpld/app/tx/detail/InvariantCheck.cpp:68-70`). Delegation is permitted for this type
  (`include/xrpl/protocol/detail/transactions.macro:207`), and the generic delegation check allows delegation for a type with no
  required amendment regardless of the delegate fix state (`src/libxrpl/protocol/Permissions.cpp:182-188`). The harness does not
  model delegation execution (A8).
- [FAKTA] The ledger entry it creates is `ltPAYCHAN`, code `0x0078`, named `PayChannel` / `payment_channel`
  (`include/xrpl/protocol/detail/ledger_entries.macro:369`), with required `sfAccount`, `sfDestination`, `sfAmount`, `sfBalance`,
  `sfPublicKey`, `sfSettleDelay`, `sfOwnerNode`, `sfPreviousTxnID`, and `sfPreviousTxnLgrSeq`, and optional `sfSequence`,
  `sfExpiration`, `sfCancelAfter`, `sfSourceTag`, `sfDestinationTag`, and `sfDestinationNode`
  (`include/xrpl/protocol/detail/ledger_entries.macro:370-385`).
- [FAKTA] Entry field codes beyond the transaction fields include `sfBalance` AMOUNT code 2
  (`include/xrpl/protocol/detail/sfields.macro:253`), `sfExpiration` UINT32 code 10
  (`include/xrpl/protocol/detail/sfields.macro:76`), `sfOwnerNode` UINT64 code 4 (`include/xrpl/protocol/detail/sfields.macro:142`),
  `sfDestinationNode` UINT64 code 9 (`include/xrpl/protocol/detail/sfields.macro:147`), and `sfPreviousTxnLgrSeq` UINT32 code 5
  (`include/xrpl/protocol/detail/sfields.macro:71`).
- [FAKTA] The entry key is `keylet::payChan(src, dst, seq)`, hashing source, destination, and sequence under the
  `XRP_PAYMENT_CHANNEL` namespace (character `'x'`, `src/libxrpl/protocol/Indexes.cpp:79`) into an `ltPAYCHAN` key
  (`src/libxrpl/protocol/Indexes.cpp:403-408`).

## A2. Preflight (own)

- [FAKTA] `PayChanCreate::preflight` has exactly three checks, in this order, and otherwise returns `tesSUCCESS`
  (`src/xrpld/app/tx/detail/PayChan.cpp:185-198`). Own preflight reads no ledger state: it reads only `sfAmount`, `sfAccount`,
  `sfDestination`, and `sfPublicKey` from the transaction (`src/xrpld/app/tx/detail/PayChan.cpp:188-195`).
- [FAKTA] Step 1: if `sfAmount` is not XRP or is less than or equal to zero, the result is `temBAD_AMOUNT`
  (`src/xrpld/app/tx/detail/PayChan.cpp:188-189`). The `isXRP` helper it calls tests whether the amount is native
  (`include/xrpl/protocol/STAmount.h:796-799`).
- [ANALISIS] Both halves share one code: a positive issued-asset amount and a zero or negative native amount are indistinguishable
  by result. The smallest passing amount is the smallest positive native unit; preflight imposes no upper bound, leaving
  affordability to preclaim (A3).
- [FAKTA] Step 2: if `sfAccount` equals `sfDestination`, the result is `temDST_IS_SRC`
  (`src/xrpld/app/tx/detail/PayChan.cpp:191-192`). A channel to oneself is therefore rejected before any account existence check.
- [FAKTA] Step 3: if `publicKeyType(ctx.tx[sfPublicKey])` yields no key type, the result is `temMALFORMED`
  (`src/xrpld/app/tx/detail/PayChan.cpp:194-195`). The helper it calls accepts exactly a 33-byte key whose first byte is `0xED`
  (ed25519) or `0x02`/`0x03` (secp256k1), and nothing else (`src/libxrpl/protocol/PublicKey.cpp:224-236`).
- [ANALISIS] The key check is purely structural: length and prefix byte. Own preflight does not check that the key belongs to the
  source, the destination, or the signing key, and no later stage of this transactor checks that either
  (`src/xrpld/app/tx/detail/PayChan.cpp:185-328`).
- [ANALISIS] Negative space in own preflight: `sfSettleDelay` is never validated here or later, so a settle delay of 0 passes every
  stage of this transactor; `sfCancelAfter` is not compared to any clock here (its only check is fix-gated in `doApply`, A4); and
  `sfDestinationTag` presence or value is not examined here (A3).
- [ANALISIS] Ordering around own preflight is generic: an invalid flag is reported before any of the three checks, because
  `preflight1` runs before the transactor's own `preflight` (`src/xrpld/app/tx/detail/Transactor.h:425-429`), and every own
  preflight outcome is reported before any preclaim outcome, because preflight as a whole precedes preclaim dispatch
  (`src/xrpld/app/tx/detail/applySteps.cpp:196-221`).

## A3. Preclaim: account, reserve and funds, destination

- [FAKTA] The class does define `preclaim` (`src/xrpld/app/tx/detail/PayChan.h:45-46`), implemented at
  `src/xrpld/app/tx/detail/PayChan.cpp:200-256`. Before it runs, generic dispatch performs sequence-proxy,
  prior-transaction/last-ledger, and signature checks, then fee and permission checks, returning early on any failure
  (`src/xrpld/app/tx/detail/applySteps.cpp:196-221`).
- [ANALISIS] A generic failure therefore precedes and masks every channel-specific outcome below; the harness models that ordering
  with a passthrough but does not reimplement those generic checks.
- [FAKTA] Step 1: the account entry named by `sfAccount` is read; if absent, the result is `terNO_ACCOUNT`
  (`src/xrpld/app/tx/detail/PayChan.cpp:203-206`). This precedes every reserve and destination check.
- [FAKTA] Step 2: the reserve is computed for `sfOwnerCount + 1`, the owner count after this channel exists, via
  `ctx.view.fees().accountReserve(...)` (`src/xrpld/app/tx/detail/PayChan.cpp:210-212`). The helper it calls returns
  `reserve + ownerCount * increment` (`include/xrpl/protocol/Fees.h:49-52`).
- [FAKTA] Step 3: if the account balance is below that reserve, the result is `tecINSUFFICIENT_RESERVE`
  (`src/xrpld/app/tx/detail/PayChan.cpp:214-215`). Step 4: otherwise, if the balance is below reserve plus `sfAmount`, the result
  is `tecUNFUNDED` (`src/xrpld/app/tx/detail/PayChan.cpp:217-218`).
- [ANALISIS] The two bounds partition the balance axis exactly: below reserve is a reserve failure, at or above reserve but below
  reserve-plus-amount is a funding failure, and exactly reserve-plus-amount passes, because both comparisons are strict
  less-than. The `+1` in the reserve means the new channel's own owner-count increment is reserved for before it exists (A5).
- [ESTIMASI] With synthetic reserve parameters base 1000 and increment 200 and a current owner count of 2, the checked reserve is
  `1000 + 3 * 200 = 1600`; for an amount of 100, balances 1599, 1600, 1699, and 1700 give `tecINSUFFICIENT_RESERVE`,
  `tecUNFUNDED`, `tecUNFUNDED`, and a pass respectively. These parameters are harness inputs, not ledger values.
- [FAKTA] Step 5: only after the funds checks is the destination account read; if absent, the result is `tecNO_DST`
  (`src/xrpld/app/tx/detail/PayChan.cpp:221-227`). A channel therefore cannot create its destination account.
- [FAKTA] Step 6: if `featureDisallowIncoming` is enabled and the destination flags contain `lsfDisallowIncomingPayChan`, the
  result is `tecNO_PERMISSION` (`src/xrpld/app/tx/detail/PayChan.cpp:229-234`). That flag is `0x10000000`
  (`include/xrpl/protocol/LedgerFormats.h:144-145`), and the feature is declared in the features macro
  (`include/xrpl/protocol/detail/features.macro:92`).
- [ANALISIS] With `featureDisallowIncoming` disabled, the same destination flag is ignored by this transactor: the opt-out only
  binds when the feature is on.
- [FAKTA] Step 7: if the destination flags contain `lsfRequireDestTag` (`0x00020000`,
  `include/xrpl/protocol/LedgerFormats.h:126-127`) and the transaction has no `sfDestinationTag`, the result is
  `tecDST_TAG_NEEDED` (`src/xrpld/app/tx/detail/PayChan.cpp:236-237`). This check is not amendment-gated.
- [FAKTA] Step 8: if `featureDepositAuth` is not enabled and the destination flags contain `lsfDisallowXRP` (`0x00080000`,
  `include/xrpl/protocol/LedgerFormats.h:130`), the result is `tecNO_TARGET` (`src/xrpld/app/tx/detail/PayChan.cpp:239-243`);
  the source comment states that obeying that flag was a bug and the feature removes it. `featureDepositAuth` is declared in the
  features macro (`include/xrpl/protocol/detail/features.macro:124`).
- [ANALISIS] Step 8 is the mirror image of step 6: there the check fires only with the feature on, here only with the feature off,
  so the same destination flag changes meaning across the amendment boundary.
- [FAKTA] Step 9: if the destination is a pseudo-account, the result is `tecNO_PERMISSION`
  (`src/xrpld/app/tx/detail/PayChan.cpp:245-252`). The source comment states this check is deliberately not amendment-gated. The
  `isPseudoAccount` helper it calls tests whether an account-root entry carries any pseudo-account discriminator field
  (`src/libxrpl/ledger/View.cpp:1201-1216`).
- [ANALISIS] Two distinct destination conditions share `tecNO_PERMISSION` (disallow-incoming opt-out and pseudo-account), at
  opposite ends of the destination block; the tag and disallow-XRP checks fire between them, so a destination that is both
  pseudo and tag-requiring reports `tecDST_TAG_NEEDED` first. Otherwise preclaim returns `tesSUCCESS`
  (`src/xrpld/app/tx/detail/PayChan.cpp:255`).
- [ANALISIS] Negative space in preclaim: it never reads any existing channel entry, so creating a second channel to the same
  destination is not checked here; it does not re-validate the amount sign, the settle delay, the public key, or `sfCancelAfter`;
  and it checks the destination's flags but never the source's.

## A4. Apply: expiry, entry creation, directories

- [FAKTA] `doApply` re-reads the source account entry; if absent it returns `tefINTERNAL`, a line the source marks
  `LCOV_EXCL_LINE` (`src/xrpld/app/tx/detail/PayChan.cpp:261-264`). This precedes every other apply step.
- [FAKTA] Step 1: only if `fixPayChanCancelAfter` is enabled, and `sfCancelAfter` is present, and the parent close time is after
  it, the result is `tecEXPIRED` (`src/xrpld/app/tx/detail/PayChan.cpp:266-271`). The fix is declared in the features macro
  (`include/xrpl/protocol/detail/features.macro:54`). The `after` helper it calls is strict: true only when the time is strictly
  greater than the mark (`src/libxrpl/ledger/View.cpp:3956-3959`).
- [ANALISIS] A `sfCancelAfter` exactly equal to the parent close time therefore passes, and with the fix disabled a past
  `sfCancelAfter` is stored on the entry unchecked. This expiry outcome is an apply-stage `tec` code, not a preflight rejection,
  so it is only reachable after preclaim has passed.
- [FAKTA] Step 2: the channel key is `keylet::payChan(account, dst, ctx_.tx.getSeqValue())`
  (`src/xrpld/app/tx/detail/PayChan.cpp:273-281`), where the sequence value comes from the transaction's sequence or ticket
  (`src/libxrpl/protocol/STTx.cpp:231-234`), and the key hashes source, destination, and that value together (A1). A new entry
  object is constructed for that key (`src/xrpld/app/tx/detail/PayChan.cpp:281`).
- [ANALISIS] Channel identity is therefore the triple (source, destination, sequence value): the same source and destination with
  a different sequence value is a different channel, and the reversed direction is a different channel again. `doApply` does not
  peek for an existing entry at the key before inserting (`src/xrpld/app/tx/detail/PayChan.cpp:275-299`).
- [FAKTA] Step 3: the entry fields are populated from the transaction: `sfAmount` as given, `sfBalance` zeroed, `sfAccount`,
  `sfDestination`, `sfSettleDelay`, and `sfPublicKey` (`src/xrpld/app/tx/detail/PayChan.cpp:283-290`), then the optional
  `sfCancelAfter`, `sfSourceTag`, and `sfDestinationTag` copied from the transaction's optional fields
  (`src/xrpld/app/tx/detail/PayChan.cpp:291-293`).
- [ANALISIS] The created channel starts with its full amount sequestered and a paid balance of exactly zero; nothing is credited
  to the destination at creation. Optional fields absent from the transaction are absent from the entry, and `sfExpiration` is
  never set by this transactor.
- [FAKTA] Step 4: only if `fixIncludeKeyletFields` is enabled, the entry's `sfSequence` is set to the transaction's sequence
  value (`src/xrpld/app/tx/detail/PayChan.cpp:294-297`); the fix is declared in the features macro
  (`include/xrpl/protocol/detail/features.macro:38`). The entry is then inserted (`src/xrpld/app/tx/detail/PayChan.cpp:299`).
- [FAKTA] Step 5: the channel is inserted into the source's owner directory, and the resulting page is stored as `sfOwnerNode`; if
  the directory insert yields no page, the result is `tecDIR_FULL`, marked `LCOV_EXCL_LINE`
  (`src/xrpld/app/tx/detail/PayChan.cpp:301-310`). The directory description helper it calls sets `sfOwner` on the directory
  entry (`src/libxrpl/ledger/View.cpp:1129-1135`).
- [FAKTA] Step 6: only if `fixPayChanRecipientOwnerDir` is enabled, the channel is also inserted into the destination's owner
  directory and the page stored as `sfDestinationNode`, with the same `tecDIR_FULL` failure
  (`src/xrpld/app/tx/detail/PayChan.cpp:312-320`); the fix is declared in the features macro
  (`include/xrpl/protocol/detail/features.macro:111`).
- [ANALISIS] Failure ordering is observable in the modelled effect list: the entry insert precedes both directory inserts, so a
  directory failure is reported after the insert step, and a recipient-directory failure keeps the owner-directory step. Neither
  failure path deducts the amount or increments the owner count, because both happen after the directories (A5). Whether the
  partial effects persist after a `tecDIR_FULL` return is a property of the surrounding apply machinery, which this pack does
  not model (A8).

## A5. Apply: balance deduction and owner count

- [FAKTA] Step 7: the source balance is reduced by exactly `sfAmount`, the owner count is adjusted by +1, the account entry is
  updated, and `doApply` returns `tesSUCCESS` (`src/xrpld/app/tx/detail/PayChan.cpp:322-328`).
- [FAKTA] The count helper it calls returns silently, changing nothing, when the account entry passed to it is null; otherwise it
  confines the adjusted count, records the change, writes `sfOwnerCount`, and updates the entry
  (`src/libxrpl/ledger/View.cpp:1110-1126`). `sfOwnerCount` is UINT32 code 13 (`include/xrpl/protocol/detail/sfields.macro:79`).
  On this path the entry passed is the one already peeked at the start of `doApply`
  (`src/xrpld/app/tx/detail/PayChan.cpp:262-264`), so the null case is not reachable from this transactor as written.
- [ANALISIS] The reserve checked in preclaim and the count incremented here are the same +1 seen from two stages: preclaim
  reserves for `ownerCount + 1` (A3), and apply makes that count real while moving `sfAmount` out of the spendable balance into
  the channel entry. The destination's balance and owner count are untouched by creation, even when the recipient directory
  insert (A4) links the channel into the destination's directory.
- [ESTIMASI] Under the modelled rules with balance 1700, amount 100, and owner count 2, a successful creation leaves balance 1600
  and owner count 3; with balance 5, amount 1, and owner count 0, it leaves balance 4 and owner count 1. The deduction is
  exactly the amount and the increment exactly one, independent of settle delay, tags, or key type.
- [ANALISIS] Negative space in apply: it never credits the destination, never sets `sfExpiration`, never deletes or modifies any
  existing channel, never checks for a duplicate channel to the same destination, and never re-checks the destination's flags,
  existence, or pseudo-account status after preclaim.

## A6. Ordering composition

- [ANALISIS] The complete modelled order is: format construction; the absent type feature gate and base extra-feature check;
  generic flag checks under the `fix1543`-dependent mask; own preflight amount, destination-is-source, and public-key checks;
  generic preclaim passthrough; own preclaim source account, reserve, funds, destination existence, disallow-incoming, dest-tag,
  disallow-XRP, and pseudo-account checks; `doApply` account re-read; fix-gated expiry; entry construction and insert; owner
  directory; fix-gated recipient directory; balance deduction; owner-count increment; account update. Each stage's failure masks
  every later stage.
- [ANALISIS] Amendment state changes outcomes at six points without any `temDISABLED`: `fix1543` decides whether non-universal
  flag bits are rejected, `featureDisallowIncoming` decides whether the destination opt-out binds, `featureDepositAuth` decides
  whether `lsfDisallowXRP` binds (inverted), `fixPayChanCancelAfter` decides whether a past `sfCancelAfter` is `tecEXPIRED`,
  `fixIncludeKeyletFields` decides whether the entry carries `sfSequence`, and `fixPayChanRecipientOwnerDir` decides whether the
  destination directory is linked. The same transaction bytes can therefore succeed, fail, or produce a differently shaped entry
  depending on amendment state.
- [ANALISIS] Three result codes each cover two distinct conditions: `temBAD_AMOUNT` for non-native and for non-positive amounts
  (A2), `tecNO_PERMISSION` for the disallow-incoming opt-out and for a pseudo-account destination (A3), and `tecDIR_FULL` for
  the owner and recipient directory inserts (A4). A caller seeing only the code cannot tell which fired; the stage and inputs
  can.
- [FAKTA] `tesSUCCESS` is code 0 (`include/xrpl/protocol/TER.h:244`). `temMALFORMED` is -299
  (`include/xrpl/protocol/TER.h:87`), and the tem codes then run in declaration order, with `temBAD_AMOUNT`
  (`include/xrpl/protocol/TER.h:89`), `temDST_IS_SRC` (`include/xrpl/protocol/TER.h:108`), `temINVALID_FLAG`
  (`include/xrpl/protocol/TER.h:111`), and `temDISABLED` (`include/xrpl/protocol/TER.h:114`) among them.
- [ESTIMASI] Counting from `temMALFORMED` at -299 in declaration order gives `temBAD_AMOUNT` -298, `temDST_IS_SRC` -279,
  `temINVALID_FLAG` -276, and `temDISABLED` -273; these are arithmetic on the cited declarations, not separately read constants.
- [FAKTA] `tefFAILURE` is -199 (`include/xrpl/protocol/TER.h:166`), with `tefINTERNAL` following in declaration order
  (`include/xrpl/protocol/TER.h:173`). `terRETRY` is -99 (`include/xrpl/protocol/TER.h:214`), with `terNO_ACCOUNT` following
  (`include/xrpl/protocol/TER.h:217`).
- [ESTIMASI] The same counting gives `tefINTERNAL` -192 and `terNO_ACCOUNT` -96.
- [FAKTA] The tec codes on this path carry explicit values: `tecDIR_FULL` 121 (`include/xrpl/protocol/TER.h:287`), `tecNO_DST`
  124 (`include/xrpl/protocol/TER.h:290`), `tecUNFUNDED` 129 (`include/xrpl/protocol/TER.h:295`), `tecNO_TARGET` 138
  (`include/xrpl/protocol/TER.h:304`), `tecNO_PERMISSION` 139 (`include/xrpl/protocol/TER.h:305`),
  `tecINSUFFICIENT_RESERVE` 141 (`include/xrpl/protocol/TER.h:307`), `tecDST_TAG_NEEDED` 143
  (`include/xrpl/protocol/TER.h:309`), and `tecEXPIRED` 148 (`include/xrpl/protocol/TER.h:314`).
- [ANALISIS] Complete negative-case map, in the order the checks can first fire: missing required field (construction rejection,
  no TER); any non-universal flag bit with `fix1543` enabled, or the inner-batch bit without `featureBatch`
  (`temINVALID_FLAG`); non-native or non-positive amount (`temBAD_AMOUNT`); destination equal to source (`temDST_IS_SRC`);
  structurally invalid public key (`temMALFORMED`); generic preclaim failure (passthrough); missing source account
  (`terNO_ACCOUNT`); balance below the reserve for owner count +1 (`tecINSUFFICIENT_RESERVE`); balance below reserve plus amount
  (`tecUNFUNDED`); missing destination (`tecNO_DST`); destination disallow-incoming opt-out with its feature on
  (`tecNO_PERMISSION`); required dest tag absent (`tecDST_TAG_NEEDED`); destination disallow-XRP with `featureDepositAuth` off
  (`tecNO_TARGET`); pseudo-account destination (`tecNO_PERMISSION`); source account missing again in `doApply` (`tefINTERNAL`);
  past `sfCancelAfter` with its fix on (`tecEXPIRED`); owner or recipient directory insert failure (`tecDIR_FULL`). No
  `temDISABLED` case exists for this type, and no duplicate-channel, settle-delay, key-ownership, or destination-consent case
  exists anywhere in the path beyond the destination checks listed.
- [ANALISIS] The code families are as informative as the codes: every caller-input problem in preflight is a tem code, the
  missing source account is the only ter code, every destination and funds problem is a tec code, and the single tef code
  indicates ledger-state inconsistency rather than a malformed request, matching its `LCOV_EXCL_LINE` mark (A4).

## A8. Limitations: proven, modelled, unproven

- Source-proven [FAKTA]: format and field codes, the absent type gate, the absent `checkExtraFeatures` override, the
  `fix1543`-dependent flag mask, branch order in preflight, preclaim, and `doApply`, the six amendment-sensitive points, entry
  shape and key derivation, reserve/funds bounds, balance deduction, and the single owner-count increment, as cited above, at
  the single pinned commit named at the top. Behaviour at any other commit is out of scope.
- Modelled only [ANALISIS]/[ESTIMASI]: the harness mirrors that branch order in Python with synthetic inputs. It does not execute
  postfiatd, does not serialize transactions, and observes no ledger, so it cannot evidence consensus, fee, signature,
  sequence-proxy, ticket, delegation, or reserve behaviour beyond the rules stated in the source. Reserve base and increment,
  balances, and amounts in the harness are synthetic integers chosen to exercise the bounds, not measured ledger parameters; the
  numeric TER values counted from declaration order and all numeric examples are modelled interpretations of the cited code,
  checked for internal consistency by the harness cases, not measured on a ledger.
- Unproven / not executed: paths the source marks `LCOV_EXCL_LINE` (the `doApply` `tefINTERNAL` return and both `tecDIR_FULL`
  returns) are modelled from the code text; no claim is made that upstream tests reach them. Partial-effect persistence after a
  failing directory insert, directory-page behaviour, owner-count confinement at its limits, invariant enforcement, metadata
  contents, and the fund/claim/close behaviour of an existing channel are not analysed. The missing-required-field path produces
  no TER in the source; its harness label is a modelling label, flagged wherever it appears.
