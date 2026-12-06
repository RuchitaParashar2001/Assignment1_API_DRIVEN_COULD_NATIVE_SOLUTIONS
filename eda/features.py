"""M2.05 Binning and M2.06 Encoding."""
import pandas as pd

from . import config as C
from .logger import get_logger, log_activity


def _looks_normalized(s: pd.Series) -> bool:
    return s.min() >= 0 and s.max() <= 1


@log_activity("M2.05", "Binning (age, income, loan amount)")
def bin_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add <col>_group columns for age, income and loan amount.

    Business-friendly fixed bins are used on original values. If Member 1 sends
    Min-Max scaled values (0-1), fixed bins would be meaningless, so we fall
    back to quantile bins and log a warning.
    """
    log = get_logger()
    out = df.copy()
    for col, spec in C.BINS.items():
        new = f"{col}_group"
        if _looks_normalized(out[col]):
            log.warning(f"{col} looks Min-Max normalized - using {C.QUANTILE_BINS} quantile bins. "
                        "Ask Member 1 for the un-normalized cleaned file for business bins.")
            out[new] = pd.qcut(out[col], q=C.QUANTILE_BINS, duplicates="drop").astype(str)
        else:
            out[new] = pd.cut(out[col], bins=spec["edges"], labels=spec["labels"],
                              right=True, include_lowest=True)
        log.info(f"{new}: {out[new].value_counts(sort=False).to_dict()}")
    return out


@log_activity("M2.06", "Encoding (loan purpose, home ownership, loan grade)")
def encode_features(df: pd.DataFrame) -> pd.DataFrame:
    """Model-ready encoding.

    - loan_grade                -> ordinal (A=0 ... G=6), grades are ordered by risk
    - cb_person_default_on_file -> binary (N=0, Y=1)
    - loan_intent, person_home_ownership -> one-hot (no natural order)
    Binned *_group columns are dropped (they duplicate the numeric columns).
    """
    out = df.drop(columns=[c for c in df.columns if c.endswith("_group")]).copy()
    for col, mapping in {**C.ORDINAL_MAP, **C.BINARY_MAP}.items():
        unknown = set(out[col].dropna().unique()) - set(mapping)
        if unknown:
            raise ValueError(f"Unexpected values in {col}: {sorted(unknown)}")
        out[col] = out[col].map(mapping).astype(int)
    out = pd.get_dummies(out, columns=C.ONE_HOT_COLS, prefix=C.ONE_HOT_COLS, dtype=int)
    get_logger().info(f"Encoded dataset shape: {out.shape}")
    return out
