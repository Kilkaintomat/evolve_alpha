"""Copy this file, edit evaluate, and pass it with --objective-file."""
DESCRIPTION = "Mean RankIC x 100 minus 0.25 x annual signal turnover; larger is better."


def evaluate(*, metrics, factor, panel, returns):
    # factor: wide signal, panel: evaluation data only; returns: B1/B2 return series.
    # This is the final score: no additional turnover penalty is applied afterwards.
    return 100 * metrics["rank_ic"] - 0.25 * metrics["signal_turnover_ann"]
