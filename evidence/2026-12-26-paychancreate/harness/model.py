#!/usr/bin/env python3
"""Synthetic branch model of PayChanCreate (PaymentChannelCreate) at a
pinned commit.

This harness is synthetic: it does NOT execute postfiatd, does not build
or link any upstream code, and observes no ledger. It mirrors, in pure
Python (standard library only), the branch order read from the pinned
source: the absent type feature gate, the fix1543-dependent flag mask,
the transactor's own preflight (amount, destination-is-source, public
key), generic preclaim checks, the transactor's preclaim (account,
reserve/funds, destination checks), and doApply (account re-read,
optional expired-cancel check, entry creation, owner and recipient
directories, balance deduction, owner-count increment). Result strings
are the TER names used by that source; one label ("format_rejected") is
a modelling label for a path where the source produces no TER at all,
and is marked as such in the report. Amounts are modelled as integer
drops; reserve parameters are synthetic inputs, not ledger values.
"""

import hashlib
import json
import sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"

TF_FULLY_CANONICAL_SIG = 0x80000000
TF_INNER_BATCH_TXN = 0x40000000
TF_UNIVERSAL = TF_FULLY_CANONICAL_SIG | TF_INNER_BATCH_TXN
UNIVERSAL_MASK = (~TF_UNIVERSAL) & 0xFFFFFFFF

# Destination-account ledger flags read in preclaim.
LSF_REQUIRE_DEST_TAG = 0x00020000
LSF_DISALLOW_XRP = 0x00080000
LSF_DISALLOW_INCOMING_PAYCHAN = 0x10000000

# (field, style): type-specific fields, then common fields.
TX_FIELDS = (
    ("sfDestination", "soeREQUIRED"),
    ("sfAmount", "soeREQUIRED"),
    ("sfSettleDelay", "soeREQUIRED"),
    ("sfPublicKey", "soeREQUIRED"),
    ("sfCancelAfter", "soeOPTIONAL"),
    ("sfDestinationTag", "soeOPTIONAL"),
    ("sfTransactionType", "soeREQUIRED"),
    ("sfFlags", "soeOPTIONAL"),
    ("sfSourceTag", "soeOPTIONAL"),
    ("sfAccount", "soeREQUIRED"),
    ("sfSequence", "soeREQUIRED"),
    ("sfPreviousTxnID", "soeOPTIONAL"),
    ("sfLastLedgerSequence", "soeOPTIONAL"),
    ("sfAccountTxnID", "soeOPTIONAL"),
    ("sfFee", "soeREQUIRED"),
    ("sfOperationLimit", "soeOPTIONAL"),
    ("sfMemos", "soeOPTIONAL"),
    ("sfSigningPubKey", "soeREQUIRED"),
    ("sfTicketSequence", "soeOPTIONAL"),
    ("sfTxnSignature", "soeOPTIONAL"),
    ("sfSigners", "soeOPTIONAL"),
    ("sfNetworkID", "soeOPTIONAL"),
    ("sfDelegate", "soeOPTIONAL"),
)

ALL_REQUIRED = frozenset(
    name for name, style in TX_FIELDS if style == "soeREQUIRED")
ALL_FIELDS = frozenset(name for name, _ in TX_FIELDS)


def format_check(present_fields):
    for name, style in TX_FIELDS:
        if style == "soeREQUIRED" and name not in present_fields:
            return "format_rejected"
    return "format_ok"


def gate(amendment=None, enabled=False):
    """invokePreflight feature gate. This type's amendment is uint256{},
    which getTxFeature maps to no feature, so no temDISABLED can fire."""
    if amendment is not None and not enabled:
        return "temDISABLED"
    return "tesSUCCESS"


def check_extra_features():
    """PayChanCreate defines no override: the base returns true."""
    return True


def flags_mask(fix1543=True):
    """getFlagsMask: tfUniversalMask with fix1543, else 0 (any flags)."""
    return UNIVERSAL_MASK if fix1543 else 0


def flag_check(flags, fix1543=True, feature_batch=True):
    if flags & flags_mask(fix1543):
        return "temINVALID_FLAG"
    if flags & TF_INNER_BATCH_TXN and not feature_batch:
        return "temINVALID_FLAG"
    return "tesSUCCESS"


def public_key_type(key_bytes):
    """33 bytes, first byte 0xED (ed25519) or 0x02/0x03 (secp256k1)."""
    if len(key_bytes) == 33:
        if key_bytes[0] == 0xED:
            return "ed25519"
        if key_bytes[0] in (0x02, 0x03):
            return "secp256k1"
    return None


def own_preflight(amount=100, is_xrp=True, account="alice",
                  destination="bob", public_key=(0xED,) + (1,) * 32):
    """PayChanCreate::preflight in source order."""
    if not is_xrp or amount <= 0:
        return "temBAD_AMOUNT"
    if account == destination:
        return "temDST_IS_SRC"
    if public_key_type(public_key) is None:
        return "temMALFORMED"
    return "tesSUCCESS"


def account_reserve(owner_count, reserve_base=1000, increment=200):
    """Fees::accountReserve: base + owner_count * increment."""
    return reserve_base + owner_count * increment


def preclaim(account_exists=True, balance=100000, owner_count=2,
             reserve_base=1000, increment=200, amount=100,
             destination_exists=True, destination_flags=0,
             destination_tag_present=False,
             feature_disallow_incoming=True,
             feature_deposit_auth=True, destination_is_pseudo=False):
    """PayChanCreate::preclaim in source order. The reserve is computed
    for owner_count + 1, the count after this channel is created."""
    if not account_exists:
        return "terNO_ACCOUNT"
    reserve = account_reserve(owner_count + 1, reserve_base, increment)
    if balance < reserve:
        return "tecINSUFFICIENT_RESERVE"
    if balance < reserve + amount:
        return "tecUNFUNDED"
    if not destination_exists:
        return "tecNO_DST"
    if (feature_disallow_incoming
            and destination_flags & LSF_DISALLOW_INCOMING_PAYCHAN):
        return "tecNO_PERMISSION"
    if (destination_flags & LSF_REQUIRE_DEST_TAG
            and not destination_tag_present):
        return "tecDST_TAG_NEEDED"
    if (not feature_deposit_auth
            and destination_flags & LSF_DISALLOW_XRP):
        return "tecNO_TARGET"
    if destination_is_pseudo:
        return "tecNO_PERMISSION"
    return "tesSUCCESS"


def paychan_key(account, destination, seq_value):
    """keylet::payChan identity: (source, destination, seq value)."""
    return (account, destination, seq_value)


def do_apply(account_exists=True, amount=100, account="alice",
             destination="bob", settle_delay=60,
             public_key=(0xED,) + (1,) * 32, seq_value=7,
             cancel_after=None, source_tag=None, destination_tag=None,
             parent_close_time=1000, fix_paychan_cancel_after=True,
             fix_include_keylet_fields=True,
             fix_paychan_recipient_owner_dir=True,
             owner_dir_ok=True, recipient_dir_ok=True,
             balance=100000, owner_count=2):
    """PayChanCreate::doApply in source order. Returns (result, effects,
    entry, balance, owner_count); entry is the modelled ltPAYCHAN field
    dict, or None when no entry was inserted."""
    effects = []
    if not account_exists:
        return ("tefINTERNAL", (), None, balance, owner_count)
    if fix_paychan_cancel_after and cancel_after is not None:
        # after(now, mark) is strict: now > mark.
        if parent_close_time > cancel_after:
            return ("tecEXPIRED", (), None, balance, owner_count)
    entry = {
        "sfAmount": amount,
        "sfBalance": 0,
        "sfAccount": account,
        "sfDestination": destination,
        "sfSettleDelay": settle_delay,
        "sfPublicKey": public_key,
    }
    if cancel_after is not None:
        entry["sfCancelAfter"] = cancel_after
    if source_tag is not None:
        entry["sfSourceTag"] = source_tag
    if destination_tag is not None:
        entry["sfDestinationTag"] = destination_tag
    if fix_include_keylet_fields:
        entry["sfSequence"] = seq_value
    effects.append("insert_paychan")
    if not owner_dir_ok:
        return ("tecDIR_FULL", tuple(effects), entry, balance,
                owner_count)
    entry["sfOwnerNode"] = 0
    effects.append("owner_dir_insert")
    if fix_paychan_recipient_owner_dir:
        if not recipient_dir_ok:
            return ("tecDIR_FULL", tuple(effects), entry, balance,
                    owner_count)
        entry["sfDestinationNode"] = 0
        effects.append("recipient_dir_insert")
    balance -= amount
    effects.append("deduct_amount")
    owner_count += 1
    effects.append("owner_count_plus_1")
    effects.append("update_account")
    return ("tesSUCCESS", tuple(effects), entry, balance, owner_count)


def apply_flow(present_fields=None, flags=0, fix1543=True,
               feature_batch=True, generic_preclaim="tesSUCCESS",
               **kwargs):
    """Full modelled order: format, gate, flags, own preflight, generic
    preclaim passthrough, own preclaim, doApply. Keyword arguments are
    split between the stages that read them."""
    if present_fields is None:
        present_fields = ALL_REQUIRED
    if format_check(present_fields) != "format_ok":
        return ("format_rejected", ())
    result = gate()
    if result != "tesSUCCESS":
        return (result, ())
    if not check_extra_features():
        return ("temDISABLED", ())
    result = flag_check(flags, fix1543, feature_batch)
    if result != "tesSUCCESS":
        return (result, ())
    preflight_keys = ("amount", "is_xrp", "account", "destination",
                      "public_key")
    result = own_preflight(**{k: kwargs[k] for k in preflight_keys
                              if k in kwargs})
    if result != "tesSUCCESS":
        return (result, ())
    if generic_preclaim != "tesSUCCESS":
        return (generic_preclaim, ())
    preclaim_keys = ("account_exists", "balance", "owner_count",
                     "reserve_base", "increment", "amount",
                     "destination_exists", "destination_flags",
                     "destination_tag_present",
                     "feature_disallow_incoming", "feature_deposit_auth",
                     "destination_is_pseudo")
    result = preclaim(**{k: kwargs[k] for k in preclaim_keys
                         if k in kwargs})
    if result != "tesSUCCESS":
        return (result, ())
    apply_keys = ("account_exists", "amount", "account", "destination",
                  "settle_delay", "public_key", "seq_value",
                  "cancel_after", "source_tag", "destination_tag",
                  "parent_close_time", "fix_paychan_cancel_after",
                  "fix_include_keylet_fields",
                  "fix_paychan_recipient_owner_dir", "owner_dir_ok",
                  "recipient_dir_ok", "balance", "owner_count")
    result, effects, _, _, _ = do_apply(
        **{k: kwargs[k] for k in apply_keys if k in kwargs})
    return (result, effects)


def check(name, detail, condition):
    return {"case": name, "detail": detail, "pass": bool(condition)}


def run_cases():
    cases = []
    add = cases.append
    ed_key = (0xED,) + (1,) * 32

    # Format, gate, flags.
    add(check("format_required_fields_present",
              "four type-specific plus common required fields present: "
              "format ok",
              format_check(ALL_REQUIRED) == "format_ok"))
    add(check("format_missing_destination_rejected",
              "sfDestination absent: construction rejects, no TER",
              format_check(ALL_REQUIRED - {"sfDestination"})
              == "format_rejected"))
    add(check("format_missing_amount_settle_or_pubkey_rejected",
              "sfAmount, sfSettleDelay, or sfPublicKey absent: each "
              "rejects, no TER",
              all(format_check(ALL_REQUIRED - {f}) == "format_rejected"
                  for f in ("sfAmount", "sfSettleDelay", "sfPublicKey"))))
    add(check("format_optional_fields_absent_or_present_ok",
              "sfCancelAfter/sfDestinationTag and common optionals "
              "absent or all present: format ok either way",
              format_check(ALL_REQUIRED) == "format_ok"
              and format_check(ALL_FIELDS) == "format_ok"))
    add(check("gate_no_amendment_never_disabled",
              "amendment uint256{} maps to no feature: gate passes "
              "regardless of enabled state",
              gate() == "tesSUCCESS" and gate(enabled=True)
              == "tesSUCCESS"))
    add(check("gate_check_extra_features_base_true",
              "no checkExtraFeatures override on PayChanCreate: base "
              "returns true, no second gate",
              check_extra_features() is True))
    add(check("flags_fix1543_zero_and_canonical_pass",
              "fix1543 on: flags=0 and tfFullyCanonicalSig pass the "
              "tfUniversalMask check",
              flag_check(0) == "tesSUCCESS"
              and flag_check(TF_FULLY_CANONICAL_SIG) == "tesSUCCESS"))
    add(check("flags_fix1543_universal_both_pass_with_batch",
              "fix1543 on, featureBatch on: both universal bits pass",
              flag_check(TF_UNIVERSAL, feature_batch=True)
              == "tesSUCCESS"))
    add(check("flags_fix1543_low_bit_invalid",
              "fix1543 on: flags=0x00000001, 0x20000000, and "
              "0xFFFFFFFF -> temINVALID_FLAG",
              flag_check(0x00000001) == "temINVALID_FLAG"
              and flag_check(0x20000000) == "temINVALID_FLAG"
              and flag_check(0xFFFFFFFF) == "temINVALID_FLAG"))
    add(check("flags_without_fix1543_any_flags_pass_mask",
              "fix1543 off: mask is 0, so low and high non-universal "
              "bits pass the mask check",
              flags_mask(fix1543=False) == 0
              and flag_check(0x00000001, fix1543=False) == "tesSUCCESS"
              and flag_check(0x20000000, fix1543=False) == "tesSUCCESS"))
    add(check("flags_without_fix1543_all_bits_pass_with_batch",
              "fix1543 off, featureBatch on: flags=0xFFFFFFFF passes",
              flag_check(0xFFFFFFFF, fix1543=False, feature_batch=True)
              == "tesSUCCESS"))
    add(check("flags_inner_batch_without_batch_feature_invalid",
              "tfInnerBatchTxn with featureBatch off -> "
              "temINVALID_FLAG, with or without fix1543",
              flag_check(TF_INNER_BATCH_TXN, feature_batch=False)
              == "temINVALID_FLAG"
              and flag_check(TF_INNER_BATCH_TXN, fix1543=False,
                             feature_batch=False) == "temINVALID_FLAG"))

    # Own preflight: amount, destination-is-source, public key.
    add(check("preflight_non_xrp_amount_bad_amount",
              "non-native sfAmount -> temBAD_AMOUNT even when positive",
              own_preflight(amount=100, is_xrp=False)
              == "temBAD_AMOUNT"))
    add(check("preflight_zero_amount_bad_amount",
              "sfAmount=0 is not above zero -> temBAD_AMOUNT",
              own_preflight(amount=0) == "temBAD_AMOUNT"))
    add(check("preflight_negative_amount_bad_amount",
              "sfAmount below zero -> temBAD_AMOUNT",
              own_preflight(amount=-1) == "temBAD_AMOUNT"))
    add(check("preflight_positive_xrp_distinct_dst_valid_key_passes",
              "positive native amount, destination differs, valid "
              "key: tesSUCCESS",
              own_preflight(amount=1) == "tesSUCCESS"))
    add(check("preflight_destination_is_source",
              "sfAccount == sfDestination -> temDST_IS_SRC",
              own_preflight(destination="alice") == "temDST_IS_SRC"))
    add(check("preflight_bad_amount_precedes_destination_is_source",
              "zero amount plus destination==source -> "
              "temBAD_AMOUNT, second check not reached",
              own_preflight(amount=0, destination="alice")
              == "temBAD_AMOUNT"))
    add(check("preflight_destination_is_source_precedes_bad_key",
              "destination==source plus invalid key -> temDST_IS_SRC, "
              "key check not reached",
              own_preflight(destination="alice", public_key=(4,) * 33)
              == "temDST_IS_SRC"))
    add(check("preflight_ed25519_key_passes",
              "33-byte key with first byte 0xED is ed25519: passes",
              public_key_type(ed_key) == "ed25519"
              and own_preflight(public_key=ed_key) == "tesSUCCESS"))
    add(check("preflight_secp256k1_key_passes",
              "33-byte key with first byte 0x02 or 0x03 is "
              "secp256k1: passes",
              public_key_type((0x02,) + (1,) * 32) == "secp256k1"
              and public_key_type((0x03,) + (1,) * 32) == "secp256k1"
              and own_preflight(public_key=(0x03,) + (1,) * 32)
              == "tesSUCCESS"))
    add(check("preflight_bad_key_malformed",
              "32-byte key, 34-byte key, and 33-byte key with first "
              "byte 0x04 -> temMALFORMED",
              own_preflight(public_key=(0xED,) + (1,) * 31)
              == "temMALFORMED"
              and own_preflight(public_key=(0xED,) + (1,) * 33)
              == "temMALFORMED"
              and own_preflight(public_key=(0x04,) + (1,) * 32)
              == "temMALFORMED"))

    # Preclaim: account, reserve/funds, destination checks.
    # Default synthetic reserve: base 1000, increment 200, owner_count 2
    # so the checked reserve is for 3 owners: 1000 + 3*200 = 1600.
    add(check("preclaim_no_account_ter_no_account",
              "source account entry absent -> terNO_ACCOUNT",
              preclaim(account_exists=False) == "terNO_ACCOUNT"))
    add(check("preclaim_no_account_precedes_reserve_and_destination",
              "absent source plus empty balance plus absent "
              "destination -> terNO_ACCOUNT only",
              preclaim(account_exists=False, balance=0,
                       destination_exists=False) == "terNO_ACCOUNT"))
    add(check("preclaim_balance_below_reserve_insufficient_reserve",
              "balance 1599 below reserve 1600 for owner_count+1 -> "
              "tecINSUFFICIENT_RESERVE",
              preclaim(balance=1599) == "tecINSUFFICIENT_RESERVE"))
    add(check("preclaim_balance_equal_reserve_unfunded",
              "balance exactly the reserve 1600 but amount 100 on "
              "top -> tecUNFUNDED, not insufficient reserve",
              preclaim(balance=1600) == "tecUNFUNDED"))
    add(check("preclaim_balance_one_below_reserve_plus_amount_unfunded",
              "balance 1699, reserve+amount 1700 -> tecUNFUNDED",
              preclaim(balance=1699) == "tecUNFUNDED"))
    add(check("preclaim_balance_equal_reserve_plus_amount_passes",
              "balance exactly reserve+amount 1700, destination "
              "plain: tesSUCCESS (both bounds are strict below)",
              preclaim(balance=1700) == "tesSUCCESS"))
    add(check("preclaim_reserve_uses_owner_count_plus_one",
              "reserve checked is base+(owner_count+1)*increment: "
              "owner_count 0 checks 1200, owner_count 5 checks 2200",
              account_reserve(0 + 1) == 1200
              and account_reserve(5 + 1) == 2200
              and preclaim(balance=1199, owner_count=0, amount=1)
              == "tecINSUFFICIENT_RESERVE"
              and preclaim(balance=2200, owner_count=5, amount=1)
              == "tecUNFUNDED"))
    add(check("preclaim_insufficient_reserve_precedes_no_destination",
              "below reserve plus absent destination -> "
              "tecINSUFFICIENT_RESERVE, destination not read yet",
              preclaim(balance=0, destination_exists=False)
              == "tecINSUFFICIENT_RESERVE"))
    add(check("preclaim_unfunded_precedes_no_destination",
              "unfunded plus absent destination -> tecUNFUNDED",
              preclaim(balance=1600, destination_exists=False)
              == "tecUNFUNDED"))
    add(check("preclaim_no_destination_tec_no_dst",
              "funded source, destination entry absent -> tecNO_DST",
              preclaim(destination_exists=False) == "tecNO_DST"))
    add(check("preclaim_disallow_incoming_paychan_no_permission",
              "featureDisallowIncoming on and destination flag "
              "lsfDisallowIncomingPayChan set -> tecNO_PERMISSION",
              preclaim(destination_flags=LSF_DISALLOW_INCOMING_PAYCHAN)
              == "tecNO_PERMISSION"))
    add(check("preclaim_disallow_incoming_flag_ignored_without_feature",
              "same destination flag with featureDisallowIncoming "
              "off: tesSUCCESS",
              preclaim(destination_flags=LSF_DISALLOW_INCOMING_PAYCHAN,
                       feature_disallow_incoming=False)
              == "tesSUCCESS"))
    add(check("preclaim_require_dest_tag_without_tag_needed",
              "lsfRequireDestTag set and no sfDestinationTag -> "
              "tecDST_TAG_NEEDED",
              preclaim(destination_flags=LSF_REQUIRE_DEST_TAG)
              == "tecDST_TAG_NEEDED"))
    add(check("preclaim_require_dest_tag_with_tag_passes_and_order",
              "tag present passes; disallow-incoming is reported "
              "before the missing-tag check when both apply",
              preclaim(destination_flags=LSF_REQUIRE_DEST_TAG,
                       destination_tag_present=True) == "tesSUCCESS"
              and preclaim(
                  destination_flags=(LSF_REQUIRE_DEST_TAG
                                     | LSF_DISALLOW_INCOMING_PAYCHAN))
              == "tecNO_PERMISSION"))
    add(check("preclaim_disallow_xrp_depends_on_deposit_auth",
              "lsfDisallowXRP with featureDepositAuth off -> "
              "tecNO_TARGET; with it on, tesSUCCESS",
              preclaim(destination_flags=LSF_DISALLOW_XRP,
                       feature_deposit_auth=False) == "tecNO_TARGET"
              and preclaim(destination_flags=LSF_DISALLOW_XRP,
                           feature_deposit_auth=True) == "tesSUCCESS"))
    add(check("preclaim_pseudo_destination_no_permission_last",
              "pseudo-account destination -> tecNO_PERMISSION, and "
              "the tag and disallow-XRP checks fire before it",
              preclaim(destination_is_pseudo=True)
              == "tecNO_PERMISSION"
              and preclaim(destination_is_pseudo=True,
                           destination_flags=LSF_REQUIRE_DEST_TAG)
              == "tecDST_TAG_NEEDED"
              and preclaim(destination_is_pseudo=True,
                           destination_flags=LSF_DISALLOW_XRP,
                           feature_deposit_auth=False)
              == "tecNO_TARGET"))

    # doApply: account re-read, expiry, creation, directories, effects.
    add(check("apply_no_account_tef_internal",
              "account entry absent in doApply -> tefINTERNAL, no "
              "effects, no entry",
              do_apply(account_exists=False)[:3]
              == ("tefINTERNAL", (), None)))
    add(check("apply_expired_cancel_after_tec_expired",
              "fixPayChanCancelAfter on, sfCancelAfter 999 before "
              "parent close 1000 -> tecEXPIRED",
              do_apply(cancel_after=999)[0] == "tecEXPIRED"))
    add(check("apply_cancel_after_equal_close_not_expired",
              "sfCancelAfter equal to parent close time: after() is "
              "strict, so tesSUCCESS",
              do_apply(cancel_after=1000)[0] == "tesSUCCESS"))
    add(check("apply_past_cancel_after_ignored_without_fix",
              "past sfCancelAfter with fixPayChanCancelAfter off: "
              "tesSUCCESS, value still stored on the entry",
              do_apply(cancel_after=1,
                       fix_paychan_cancel_after=False)[0]
              == "tesSUCCESS"
              and do_apply(cancel_after=1,
                           fix_paychan_cancel_after=False)[2]
              ["sfCancelAfter"] == 1))
    add(check("apply_future_or_absent_cancel_after_passes",
              "future sfCancelAfter and absent sfCancelAfter both "
              "pass the expiry check",
              do_apply(cancel_after=1001)[0] == "tesSUCCESS"
              and do_apply(cancel_after=None)[0] == "tesSUCCESS"))
    add(check("apply_expired_precedes_insert",
              "expired path inserts nothing and changes neither "
              "balance nor owner count",
              do_apply(cancel_after=1)
              == ("tecEXPIRED", (), None, 100000, 2)))
    add(check("apply_success_effects_order",
              "insert, owner directory, recipient directory, deduct, "
              "owner count +1, update, in that order; tesSUCCESS",
              do_apply()[1] == ("insert_paychan", "owner_dir_insert",
                                "recipient_dir_insert", "deduct_amount",
                                "owner_count_plus_1", "update_account")
              and do_apply()[0] == "tesSUCCESS"))
    add(check("apply_entry_fields_amount_and_zero_balance",
              "entry stores sfAmount as given, sfBalance zeroed, "
              "account, destination, settle delay, public key",
              do_apply(amount=555)[2]["sfAmount"] == 555
              and do_apply(amount=555)[2]["sfBalance"] == 0
              and do_apply()[2]["sfAccount"] == "alice"
              and do_apply()[2]["sfDestination"] == "bob"
              and do_apply()[2]["sfSettleDelay"] == 60
              and do_apply()[2]["sfPublicKey"] == ed_key))
    add(check("apply_optional_fields_copied_only_when_present",
              "sfCancelAfter/sfSourceTag/sfDestinationTag copied "
              "when present, absent from the entry when not",
              do_apply(cancel_after=2000, source_tag=9,
                       destination_tag=8)[2]["sfSourceTag"] == 9
              and do_apply(cancel_after=2000, source_tag=9,
                           destination_tag=8)[2]["sfDestinationTag"]
              == 8
              and "sfCancelAfter" not in do_apply()[2]
              and "sfSourceTag" not in do_apply()[2]
              and "sfDestinationTag" not in do_apply()[2]))
    add(check("apply_sequence_field_only_with_include_keylet_fix",
              "sfSequence on the entry equals the seq value only "
              "with fixIncludeKeyletFields; absent without it",
              do_apply(seq_value=42)[2]["sfSequence"] == 42
              and "sfSequence" not in do_apply(
                  fix_include_keylet_fields=False)[2]))
    add(check("apply_recipient_directory_only_with_fix",
              "recipient directory insert and sfDestinationNode only "
              "with fixPayChanRecipientOwnerDir",
              "recipient_dir_insert" in do_apply()[1]
              and "sfDestinationNode" in do_apply()[2]
              and "recipient_dir_insert" not in do_apply(
                  fix_paychan_recipient_owner_dir=False)[1]
              and "sfDestinationNode" not in do_apply(
                  fix_paychan_recipient_owner_dir=False)[2]
              and do_apply(fix_paychan_recipient_owner_dir=False)[0]
              == "tesSUCCESS"))
    add(check("apply_owner_dir_full_after_insert_no_deduct",
              "owner directory insert fails -> tecDIR_FULL after "
              "insert, balance and owner count unchanged",
              do_apply(owner_dir_ok=False)
              == ("tecDIR_FULL", ("insert_paychan",),
                  do_apply(owner_dir_ok=False)[2], 100000, 2)
              and "sfOwnerNode" not in do_apply(owner_dir_ok=False)[2]))
    add(check("apply_recipient_dir_full_after_owner_no_deduct",
              "recipient directory insert fails -> tecDIR_FULL "
              "after owner insert, no deduction or count change",
              do_apply(recipient_dir_ok=False)[0] == "tecDIR_FULL"
              and do_apply(recipient_dir_ok=False)[1]
              == ("insert_paychan", "owner_dir_insert")
              and do_apply(recipient_dir_ok=False)[3:] == (100000, 2)))
    add(check("apply_balance_deducted_and_owner_count_plus_one",
              "balance falls by exactly sfAmount and owner count "
              "rises by exactly one",
              do_apply(amount=100, balance=1700, owner_count=2)[3:]
              == (1600, 3)
              and do_apply(amount=1, balance=5, owner_count=0)[3:]
              == (4, 1)))

    # Full flow ordering.
    add(check("flow_format_rejected_precedes_flags_and_preflight",
              "missing sfDestination plus invalid flag plus bad "
              "amount: format_rejected, nothing else reached",
              apply_flow(present_fields=ALL_REQUIRED - {"sfDestination"},
                         flags=1, amount=0)
              == ("format_rejected", ())))
    add(check("flow_invalid_flag_precedes_own_preflight",
              "invalid flag plus zero amount -> temINVALID_FLAG, "
              "own preflight not reached",
              apply_flow(flags=1, amount=0)
              == ("temINVALID_FLAG", ())))
    add(check("flow_own_preflight_precedes_preclaim",
              "destination==source plus absent account -> "
              "temDST_IS_SRC from preflight, preclaim not reached",
              apply_flow(destination="alice", account_exists=False)
              == ("temDST_IS_SRC", ())))
    add(check("flow_generic_preclaim_failure_passthrough",
              "a generic preclaim failure propagates before the "
              "transactor's preclaim and doApply",
              apply_flow(generic_preclaim="terPRE_SEQ")
              == ("terPRE_SEQ", ())))
    add(check("flow_preclaim_unfunded_blocks_insert",
              "unfunded source: tecUNFUNDED from preclaim, doApply "
              "never inserts",
              apply_flow(balance=1600) == ("tecUNFUNDED", ())))
    add(check("flow_full_success_creates_channel_no_destination_credit",
              "fully valid transaction: tesSUCCESS with creation "
              "effects and no credit, payment, or deletion effect "
              "for the destination; key identity is (source, "
              "destination, seq value)",
              apply_flow()[0] == "tesSUCCESS"
              and apply_flow()[1][-1] == "update_account"
              and not any("credit" in e or "payment" in e
                          or "delete" in e or "erase" in e
                          for e in apply_flow()[1])
              and paychan_key("alice", "bob", 7)
              != paychan_key("bob", "alice", 7)
              and paychan_key("alice", "bob", 7)
              != paychan_key("alice", "bob", 8)))

    return cases


def main():
    results = run_cases()
    passed = sum(1 for r in results if r["pass"])
    total = len(results)
    compact = json.dumps(results, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(compact.encode("utf-8")).hexdigest()
    payload = {
        "pin": PIN,
        "passed": passed,
        "total": total,
        "overall_pass": passed == total,
        "digest": digest,
        "cases": results,
    }
    sys.stdout.write(json.dumps(payload, sort_keys=True, indent=2) + "\n")
    if passed == total:
        sys.stderr.write(
            "HARNESS PASS: %d/%d cases passed\n" % (passed, total))
    else:
        sys.stderr.write(
            "HARNESS FAIL: %d/%d cases passed\n" % (passed, total))
    sys.stderr.write("digest: %s\n" % digest)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
