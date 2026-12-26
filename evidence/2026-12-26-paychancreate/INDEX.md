# Claim index — PayChanCreate

Pinned upstream commit `0085a1ff885d6a446369cf73a4430f75af22be55`. One row per harness case in `harness/model.py`, in harness order. The harness is synthetic and does not execute postfiatd.

| Claim | Citation; harness case | Expected | Status |
|---|---|---|---|
| C1 | `include/xrpl/protocol/detail/transactions.macro:210-217; src/libxrpl/protocol/TxFormats.cpp:32-50`; `format_required_fields_present` | format ok | verified |
| C2 | `include/xrpl/protocol/detail/transactions.macro:211; src/libxrpl/protocol/STTx.cpp:90-94`; `format_missing_destination_rejected` | format_rejected (modelling label, no TER) | verified |
| C3 | `include/xrpl/protocol/detail/transactions.macro:212-214; src/libxrpl/protocol/STTx.cpp:90-94`; `format_missing_amount_settle_or_pubkey_rejected` | format_rejected (modelling label, no TER) | verified |
| C4 | `include/xrpl/protocol/detail/transactions.macro:215-216; src/libxrpl/protocol/TxFormats.cpp:32-50`; `format_optional_fields_absent_or_present_ok` | format ok either way | verified |
| C5 | `include/xrpl/protocol/detail/transactions.macro:208; src/libxrpl/protocol/Permissions.cpp:158-160; src/xrpld/app/tx/detail/Transactor.h:416-420`; `gate_no_amendment_never_disabled` | tesSUCCESS, no temDISABLED | verified |
| C6 | `src/xrpld/app/tx/detail/PayChan.h:27-50; src/xrpld/app/tx/detail/Transactor.h:375-379`; `gate_check_extra_features_base_true` | true, no second gate | verified |
| C7 | `src/xrpld/app/tx/detail/PayChan.cpp:178-183; include/xrpl/protocol/TxFlags.h:60-63`; `flags_fix1543_zero_and_canonical_pass` | tesSUCCESS | verified |
| C8 | `include/xrpl/protocol/TxFlags.h:60-63; src/xrpld/app/tx/detail/Transactor.cpp:234-235`; `flags_fix1543_universal_both_pass_with_batch` | tesSUCCESS | verified |
| C9 | `src/xrpld/app/tx/detail/PayChan.cpp:182; src/xrpld/app/tx/detail/Transactor.cpp:87-93`; `flags_fix1543_low_bit_invalid` | temINVALID_FLAG | verified |
| C10 | `src/xrpld/app/tx/detail/PayChan.cpp:181-182`; `flags_without_fix1543_any_flags_pass_mask` | mask 0, tesSUCCESS | verified |
| C11 | `src/xrpld/app/tx/detail/PayChan.cpp:181-182; src/xrpld/app/tx/detail/Transactor.cpp:234-235`; `flags_without_fix1543_all_bits_pass_with_batch` | tesSUCCESS | verified |
| C12 | `src/xrpld/app/tx/detail/Transactor.cpp:234-235`; `flags_inner_batch_without_batch_feature_invalid` | temINVALID_FLAG either mask | verified |
| C13 | `src/xrpld/app/tx/detail/PayChan.cpp:188-189; include/xrpl/protocol/STAmount.h:796-799`; `preflight_non_xrp_amount_bad_amount` | temBAD_AMOUNT | verified |
| C14 | `src/xrpld/app/tx/detail/PayChan.cpp:188-189`; `preflight_zero_amount_bad_amount` | temBAD_AMOUNT | verified |
| C15 | `src/xrpld/app/tx/detail/PayChan.cpp:188-189`; `preflight_negative_amount_bad_amount` | temBAD_AMOUNT | verified |
| C16 | `src/xrpld/app/tx/detail/PayChan.cpp:185-198`; `preflight_positive_xrp_distinct_dst_valid_key_passes` | tesSUCCESS | verified |
| C17 | `src/xrpld/app/tx/detail/PayChan.cpp:191-192`; `preflight_destination_is_source` | temDST_IS_SRC | verified |
| C18 | `src/xrpld/app/tx/detail/PayChan.cpp:188-192`; `preflight_bad_amount_precedes_destination_is_source` | temBAD_AMOUNT, second check unreached | verified |
| C19 | `src/xrpld/app/tx/detail/PayChan.cpp:191-195`; `preflight_destination_is_source_precedes_bad_key` | temDST_IS_SRC, key check unreached | verified |
| C20 | `src/xrpld/app/tx/detail/PayChan.cpp:194-195; src/libxrpl/protocol/PublicKey.cpp:224-236`; `preflight_ed25519_key_passes` | ed25519, tesSUCCESS | verified |
| C21 | `src/libxrpl/protocol/PublicKey.cpp:224-236`; `preflight_secp256k1_key_passes` | secp256k1, tesSUCCESS | verified |
| C22 | `src/xrpld/app/tx/detail/PayChan.cpp:194-195; src/libxrpl/protocol/PublicKey.cpp:224-236`; `preflight_bad_key_malformed` | temMALFORMED | verified |
| C23 | `src/xrpld/app/tx/detail/PayChan.cpp:203-206`; `preclaim_no_account_ter_no_account` | terNO_ACCOUNT | verified |
| C24 | `src/xrpld/app/tx/detail/PayChan.cpp:203-218`; `preclaim_no_account_precedes_reserve_and_destination` | terNO_ACCOUNT only | verified |
| C25 | `src/xrpld/app/tx/detail/PayChan.cpp:210-215; include/xrpl/protocol/Fees.h:49-52`; `preclaim_balance_below_reserve_insufficient_reserve` | tecINSUFFICIENT_RESERVE | verified |
| C26 | `src/xrpld/app/tx/detail/PayChan.cpp:214-218`; `preclaim_balance_equal_reserve_unfunded` | tecUNFUNDED | verified |
| C27 | `src/xrpld/app/tx/detail/PayChan.cpp:217-218`; `preclaim_balance_one_below_reserve_plus_amount_unfunded` | tecUNFUNDED | verified |
| C28 | `src/xrpld/app/tx/detail/PayChan.cpp:214-218`; `preclaim_balance_equal_reserve_plus_amount_passes` | tesSUCCESS at exact bound | verified |
| C29 | `src/xrpld/app/tx/detail/PayChan.cpp:211-212; include/xrpl/protocol/Fees.h:49-52`; `preclaim_reserve_uses_owner_count_plus_one` | reserve for owner_count+1 | verified |
| C30 | `src/xrpld/app/tx/detail/PayChan.cpp:214-227`; `preclaim_insufficient_reserve_precedes_no_destination` | tecINSUFFICIENT_RESERVE, destination unread | verified |
| C31 | `src/xrpld/app/tx/detail/PayChan.cpp:217-227`; `preclaim_unfunded_precedes_no_destination` | tecUNFUNDED | verified |
| C32 | `src/xrpld/app/tx/detail/PayChan.cpp:225-227`; `preclaim_no_destination_tec_no_dst` | tecNO_DST | verified |
| C33 | `src/xrpld/app/tx/detail/PayChan.cpp:232-234; include/xrpl/protocol/LedgerFormats.h:144-145`; `preclaim_disallow_incoming_paychan_no_permission` | tecNO_PERMISSION | verified |
| C34 | `src/xrpld/app/tx/detail/PayChan.cpp:232-234`; `preclaim_disallow_incoming_flag_ignored_without_feature` | tesSUCCESS, flag ignored | verified |
| C35 | `src/xrpld/app/tx/detail/PayChan.cpp:236-237; include/xrpl/protocol/LedgerFormats.h:126-127`; `preclaim_require_dest_tag_without_tag_needed` | tecDST_TAG_NEEDED | verified |
| C36 | `src/xrpld/app/tx/detail/PayChan.cpp:232-237`; `preclaim_require_dest_tag_with_tag_passes_and_order` | tesSUCCESS with tag; tecNO_PERMISSION first when both | verified |
| C37 | `src/xrpld/app/tx/detail/PayChan.cpp:241-243; include/xrpl/protocol/LedgerFormats.h:130`; `preclaim_disallow_xrp_depends_on_deposit_auth` | tecNO_TARGET off; tesSUCCESS on | verified |
| C38 | `src/xrpld/app/tx/detail/PayChan.cpp:236-252; src/libxrpl/ledger/View.cpp:1201-1216`; `preclaim_pseudo_destination_no_permission_last` | tecNO_PERMISSION last | verified |
| C39 | `src/xrpld/app/tx/detail/PayChan.cpp:261-264`; `apply_no_account_tef_internal` | tefINTERNAL, no effects | verified |
| C40 | `src/xrpld/app/tx/detail/PayChan.cpp:266-271; src/libxrpl/ledger/View.cpp:3956-3959`; `apply_expired_cancel_after_tec_expired` | tecEXPIRED | verified |
| C41 | `src/xrpld/app/tx/detail/PayChan.cpp:269-270; src/libxrpl/ledger/View.cpp:3956-3959`; `apply_cancel_after_equal_close_not_expired` | tesSUCCESS, strict after | verified |
| C42 | `src/xrpld/app/tx/detail/PayChan.cpp:266-291`; `apply_past_cancel_after_ignored_without_fix` | tesSUCCESS, value stored | verified |
| C43 | `src/xrpld/app/tx/detail/PayChan.cpp:266-271`; `apply_future_or_absent_cancel_after_passes` | tesSUCCESS | verified |
| C44 | `src/xrpld/app/tx/detail/PayChan.cpp:266-299`; `apply_expired_precedes_insert` | tecEXPIRED, nothing inserted | verified |
| C45 | `src/xrpld/app/tx/detail/PayChan.cpp:281-328`; `apply_success_effects_order` | tesSUCCESS, update last | verified |
| C46 | `src/xrpld/app/tx/detail/PayChan.cpp:283-290`; `apply_entry_fields_amount_and_zero_balance` | amount stored, balance zero | verified |
| C47 | `src/xrpld/app/tx/detail/PayChan.cpp:291-293`; `apply_optional_fields_copied_only_when_present` | copied only when present | verified |
| C48 | `src/xrpld/app/tx/detail/PayChan.cpp:294-297`; `apply_sequence_field_only_with_include_keylet_fix` | sfSequence only with fix | verified |
| C49 | `src/xrpld/app/tx/detail/PayChan.cpp:312-320`; `apply_recipient_directory_only_with_fix` | recipient link only with fix | verified |
| C50 | `src/xrpld/app/tx/detail/PayChan.cpp:299-310`; `apply_owner_dir_full_after_insert_no_deduct` | tecDIR_FULL after insert, no deduct | verified |
| C51 | `src/xrpld/app/tx/detail/PayChan.cpp:312-320`; `apply_recipient_dir_full_after_owner_no_deduct` | tecDIR_FULL after owner insert, no deduct | verified |
| C52 | `src/xrpld/app/tx/detail/PayChan.cpp:322-325; src/libxrpl/ledger/View.cpp:1110-1126`; `apply_balance_deducted_and_owner_count_plus_one` | balance -amount, owner count +1 | verified |
| C53 | `include/xrpl/protocol/detail/transactions.macro:211; src/xrpld/app/tx/detail/Transactor.h:425-429`; `flow_format_rejected_precedes_flags_and_preflight` | format_rejected | verified |
| C54 | `src/xrpld/app/tx/detail/Transactor.h:425-429; src/xrpld/app/tx/detail/Transactor.cpp:87-93`; `flow_invalid_flag_precedes_own_preflight` | temINVALID_FLAG | verified |
| C55 | `src/xrpld/app/tx/detail/PayChan.cpp:191-192; src/xrpld/app/tx/detail/applySteps.cpp:196-221`; `flow_own_preflight_precedes_preclaim` | temDST_IS_SRC | verified |
| C56 | `src/xrpld/app/tx/detail/applySteps.cpp:196-221`; `flow_generic_preclaim_failure_passthrough` | generic result passthrough | verified |
| C57 | `src/xrpld/app/tx/detail/PayChan.cpp:217-218,281-299`; `flow_preclaim_unfunded_blocks_insert` | tecUNFUNDED, no insert | verified |
| C58 | `src/xrpld/app/tx/detail/PayChan.cpp:185-328; src/libxrpl/protocol/Indexes.cpp:403-408`; `flow_full_success_creates_channel_no_destination_credit` | tesSUCCESS, no destination credit | verified |
