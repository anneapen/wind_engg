import pandas as pd
import numpy as np

def pressure_coefficient(filename:str):
    """
    Returns the data frame of pressure coefficient from the wind tunnel pressure data
    """
    df=pd.read_csv(filename)
    df=df.set_index('time_s')
    df= df.drop(columns='q_ref_Pa').div(df['q_ref_Pa'], axis=0)
    Cp=df.copy()
    return Cp

def Cp_statistics(filename:str,rec_length:float, T_model:float):
    """
    Returns the statistical values of pressure coefficient for the wind tunnel pressure data
    """
    df_cp=pressure_coefficient(filename)

    #Determining peak pressure coefficient using Davenports peak factor
    df_fluct=df_cp - df_cp.mean()
    df_upcross = ((df_fluct < 0) & (df_fluct.shift(-1) > 0)).astype(int)
    #Number of zero upcrossings
    N_up = df_upcross.sum()
    #Zero upcrossing rate
    Nu_up=N_up/rec_length
    #Peak factor
    g = np.sqrt(2 * np.log(Nu_up * T_model)) + \
        0.5772 / np.sqrt(2 * np.log(Nu_up * T_model))

    #Determining peak pressure coefficient using block maxima & minima
    N_blocks=int(rec_length/T_model)
    block_max = pd.DataFrame([
        df_cp.loc[
            (df_cp.index >= i * 7) &
            (df_cp.index < (i + 1) * 7)
        ].max()
        for i in range(N_blocks)
    ])

    block_min = pd.DataFrame([
        df_cp.loc[
            (df_cp.index >= i * 7) &
            (df_cp.index < (i + 1) * 7)
        ].min()
        for i in range(N_blocks)
    ])

    Cp_stats=pd.DataFrame({
            'Cp_mean': df_cp.mean(),
            'Cp_rms': df_cp.std(ddof=0),
            'Cp_max': df_cp.max(),
            'Cp_min': df_cp.min(),
            'skewness': df_cp.skew(),
            'kurtosis': df_cp.kurt() + 3,
            'g':g,
            'Cp,peak,max':df_cp.mean()+(g*df_cp.std(ddof=0)),
            'Cp,peak,min':df_cp.mean()-(g*df_cp.std(ddof=0)),
            'Cp,block,max':block_max.mean(),
            'Cp,block,min':block_min.mean()
            
        }).round(4)
    return Cp_stats