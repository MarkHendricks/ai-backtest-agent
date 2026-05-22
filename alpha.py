import pandas as pd

def alpha(data: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """
    Mean Reversion: negate trailing MA of returns

    Params:
        data: DataFrame with MultiIndex columns (variable, security).
            Variables available: 'Open', 'High', 'Low', 'Close', 'Volume', 'Return'.
            Index by variable name to get a (date x security) DataFrame, e.g.:
                returns_wide = data["Return"]
        cfg: dict with key "alpha_lookback_days".

    Returns:
        DataFrame indexed by date with securities as columns.
    """
    lookback = int(cfg["alpha_lookback_days"])
    returns_wide = data["Return"]
    signal = -returns_wide.rolling(lookback, min_periods=lookback).mean()
    return signal
 
