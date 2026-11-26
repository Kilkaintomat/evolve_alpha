from enum import Enum


class Database(Enum):
    FX = "FX"
    STOCKS = "STOCKS"
    DERIVATIVES = "DERIVATIVES"


class TimeUnits(Enum):
    SECOND = "second"
    MINUTE = "minute"
    DAY = "day"
