from helper import TS_MEAN

def entrypoint(panel):
    volume = panel["volume"].unstack("secid")
    return TS_MEAN(volume, 5) / (volume + 1e-12)
