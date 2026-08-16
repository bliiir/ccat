# IMPORTS --------------------------------------------------------------

# Standard library imports
import pdb

# Third party imports
import pandas as pd
import numpy as np

# Local application imports
import ccat.controller.indicator.ema as ema
import ccat.controller.helper.df_magic as df_magic


# STRATEGY --------------------------------------------------------------

class Strategy:
    '''
    SAMPLE STRATEGY
    ---------------
    A minimal example strategy demonstrating how to build a strategy
    in CCAT.

    This strategy uses a simple moving-average crossover approach:
      - long  signal ( 1): the fast EMA crosses above the slow EMA
      - short signal (-1): the fast EMA crosses below the slow EMA
      - no action ( 0):    no crossover detected

    Required kwargs:
      len_ma_fast   (int):  period for the fast EMA (e.g. 10)
      len_ma_slow   (int):  period for the slow EMA (e.g. 30)
      prefix        (str):  string prefix for column names (e.g. 'sample')
    '''

    def __init__(
        self,
        df_bucket: pd.DataFrame,
        **kwargs):
        '''Initialize the strategy.

        Args:
            df_bucket (pd.DataFrame):
                Pandas dataframe with the raw timeseries data.
                Must contain at minimum the columns:
                    id, price_open, price_high, price_low,
                    price_close, volume

            **kwargs (dict):
                Keyword arguments controlling the strategy parameters.
        '''
        self.df_bucket = df_bucket
        self.kwargs = kwargs

    def source(self):
        '''Build and return the full source dataframe with all
        derived columns (indicators, features, etc.) merged together.

        Returns:
            pd.DataFrame: merged dataframe with the raw data and all
            calculated indicator columns.
        '''
        # Calculate the fast EMA on price_close
        df_ema_fast = ema.get(
            df_in = self.df_bucket,
            id = 'id',
            data = 'price_close',
            n = self.kwargs['len_ma_fast'],
            prefix = (
                f"{self.kwargs['prefix']}_"
                f"ema_fast_{self.kwargs['len_ma_fast']}"))

        # Calculate the slow EMA on price_close
        df_ema_slow = ema.get(
            df_in = self.df_bucket,
            id = 'id',
            data = 'price_close',
            n = self.kwargs['len_ma_slow'],
            prefix = (
                f"{self.kwargs['prefix']}_"
                f"ema_slow_{self.kwargs['len_ma_slow']}"))

        # Merge all dataframes into a single source dataframe
        dfs = [
            self.df_bucket,
            df_ema_fast,
            df_ema_slow]

        df = df_magic.merge(dfs = dfs, on = 'id')

        return df

    def signals(
        self,
        src: bool = False,
        cols: list = None,
        rows: int = None):
        '''Generate the signal dataframe.

        In this simple example the signal is derived directly from the
        relationship between the fast and slow EMA columns.

        Args:
            src (bool):
                If True, merge the full source dataframe into the
                output.
            cols (list):
                Optional list of columns to include in the output.
            rows (int):
                Optional number of rows to return from the end of the
                dataframe.

        Returns:
            pd.DataFrame: dataframe with at least the columns
            'id' and '<prefix>_signal'.
        '''
        col_fast = f"{self.kwargs['prefix']}_ema_fast_{self.kwargs['len_ma_fast']}_ema"
        col_slow = f"{self.kwargs['prefix']}_ema_slow_{self.kwargs['len_ma_slow']}_ema"
        col_signal = f"{self.kwargs['prefix']}_signal"

        # Build a base dataframe from the source
        df = self.source()[['id', col_fast, col_slow]].copy()

        # Derive the signal: +1 when fast > slow, -1 when fast < slow, 0 otherwise
        df[col_signal] = np.where(
            df[col_fast] > df[col_slow],  1,
            np.where(
                df[col_fast] < df[col_slow], -1,
                0))

        # Crop to the requested columns and rows
        df = df_magic.crop(df, cols=cols, rows=rows)

        return df

    def signal(self):
        '''Return only the signal value for the most recent candle.

        Returns:
            int: 1 for long, -1 for short, 0 for no action.
        '''
        col = f"{self.kwargs['prefix']}_signal"

        df = self.signals(
            rows = 1,
            cols = [col])

        signal = int(df[col].tail(1).values[0])

        return signal
