"""Credit risk EDA & feature engineering module - Member 2 (tasks M2.01-M2.15)."""
from .analysis import (analyse_dataset, business_insights, categorical_association,
                       cramers_v, numerical_correlation, validate_input)
from .features import bin_features, encode_features
from .importance import feature_importance
from .logger import log_activity, setup_logger
from .pipeline import load_data, run_eda
from .visuals import (plot_bivariate, plot_correlation_heatmap, plot_feature_importance,
                      plot_univariate)

__all__ = [
    "run_eda", "load_data", "validate_input", "analyse_dataset", "numerical_correlation",
    "categorical_association", "cramers_v", "bin_features", "encode_features",
    "feature_importance", "business_insights", "plot_correlation_heatmap",
    "plot_univariate", "plot_bivariate", "plot_feature_importance",
    "setup_logger", "log_activity",
]
