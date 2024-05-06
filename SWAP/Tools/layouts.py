from construct import Bytes, Int8, Int64, Int16, Int32, Int128
from construct import Struct as cStruct

# Raydium AMM V4 Layout
AMM_INFO_LAYOUT_V4_1 = cStruct(
    "status" / Int64,
    "nonce" / Int64,
    "orderNum" / Int64,
    "depth" / Int64,
    "coinDecimals" / Int64,
    "pcDecimals" / Int64,
    "state" / Int64,
    "resetFlag" / Int64,
    "minSize" / Int64,
    "volMaxCutRatio" / Int64,
    "amountWaveRatio" / Int64,
    "coinLotSize" / Int64,
    "pcLotSize" / Int64,
    "minPriceMultiplier" / Int64,
    "maxPriceMultiplier" / Int64,
    "systemDecimalsValue" / Int64,
    # Fees
    "minSeparateNumerator" / Int64,
    "minSeparateDenominator" / Int64,
    "tradeFeeNumerator" / Int64,
    "tradeFeeDenominator" / Int64,
    "pnlNumerator" / Int64,
    "pnlDenominator" / Int64,
    "swapFeeNumerator" / Int64,
    "swapFeeDenominator" / Int64,
    # OutPutData
    "needTakePnlCoin" / Int64,
    "needTakePnlPc" / Int64,
    "totalPnlPc" / Int64,
    "totalPnlCoin" / Int64,
    "poolTotalDepositPc" / Int128,
    "poolTotalDepositCoin" / Int128,
    "swapCoinInAmount" / Int128,
    "swapPcOutAmount" / Int128,
    "swapCoin2PcFee" / Int64,
    "swapPcInAmount" / Int128,
    "swapCoinOutAmount" / Int128,
    "swapPc2CoinFee" / Int64,

    "poolCoinTokenAccount" / Bytes(32),
    "poolPcTokenAccount" / Bytes(32),
    "coinMintAddress" / Bytes(32),
    "pcMintAddress" / Bytes(32),
    "lpMintAddress" / Bytes(32),
    "ammOpenOrders" / Bytes(32),
    "serumMarket" / Bytes(32),
    "serumProgramId" / Bytes(32),
    "ammTargetOrders" / Bytes(32),
    "poolWithdrawQueue" / Bytes(32),
    "poolTempLpTokenAccount" / Bytes(32),
    "ammOwner" / Bytes(32),
    "pnlOwner" / Bytes(32),
    # "padding" / Bytes(16 + 32)
)

# OpenBook Market Layout
MARKET_LAYOUT = cStruct(
    "blob" / Bytes(5),
    "account_flags" / Bytes(4),
    "ownAddress" / Bytes(32),
    "vault_signer_nonce" / Int64,
    "base_mint" / Bytes(32),
    "quote_mint" / Bytes(32),
    "base_vault" / Bytes(32),
    "base_deposits_total" / Int64,
    "base_fees_accrued" / Int64,
    "quote_vault" / Bytes(32),
    "quote_deposits_total" / Int64,
    "quote_fees_accrued" / Int64,
    "quote_dust_threshold" / Int64,
    "request_queue" / Bytes(32),
    "event_queue" / Bytes(32),
    "bids" / Bytes(32),
    "asks" / Bytes(32),
    "base_lot_size" / Int64,
    "quote_lot_size" / Int64,
    "fee_rate_bps" / Int64,
    "referrer_rebates_accrued" / Int64,
    # "padding" / Bytes(7)
)

# Swap Instruction Layout
SWAP_LAYOUT = cStruct(
    "instruction" / Int8,
    "amount_in" / Int64,
    "min_amount_out" / Int64
)
