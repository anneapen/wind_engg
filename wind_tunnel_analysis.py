import pandas as pd
import numpy as np

def pressure_coefficient(filename:str):
    """
    Returns the data frame of pressure coefficients 
    where:
    filename:wind tunnel pressure data file name with time (s),reference pressure,pressure values obtained for each tap
    """
    df=pd.read_csv(filename)
    df=df.set_index('time_s')
    df= df.drop(columns='q_ref_Pa').div(df['q_ref_Pa'], axis=0)
    Cp=df.copy()
    return Cp

def Cp_statistics(filename:str,rec_length:float, T_model:float):
    """
    Returns the statistical values of pressure coefficient 
    where:
    filename:wind tunnel pressure data file name with time (s),reference pressure,pressure values obtained for each tap
    rec_length:how long the wind tunnel testing lasted (in seconds)
    T_model:Model time in seconds(full scale time=model time*time ratio)
            Time ratio=Length ratio/Velocity ratio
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

def coefficients(wind_tunnel_data:str,tap_layout:str,B:float,D:float,H:float):
    """
    Returns the force coefficients and moment coefficients
    wind_tunnel_data-filename of the wind tunnel data in csv format
    tap_layout-tap layout filename
    B, D, H = full-scale building dimensions (m)
    """
    raw_data = pd.read_csv(wind_tunnel_data).set_index("time_s")
    taps = pd.read_csv(tap_layout).set_index("tap_id")

    # Pressure -> Cp (divide by MEAN q_ref, not the instantaneous one)
    q_ref = raw_data["q_ref_Pa"].mean()
    cp = raw_data.drop(columns="q_ref_Pa") / q_ref  # (time x taps)
    taps = taps.loc[cp.columns]    # make tap order identical

    # Force per tap at EVERY time step (units: Cp * m^2, i.e. force / q) 
    A = taps["trib_area_m2"]
    fx = -cp * (taps["nx"] * A)      # column-wise multiplication
    fy = -cp * (taps["ny"] * A)

    # Sum over taps -> load time series
    loads = pd.DataFrame({
        "Fx": fx.sum(axis=1),
        "Fy": fy.sum(axis=1),
        "My":  (fx * taps["z_m"]).sum(axis=1),
        "Mx": -(fy * taps["z_m"]).sum(axis=1),
        "Mz":  (fy * taps["x_m"] - fx * taps["y_m"]).sum(axis=1),
    })

    # Non-dimensional coefficient time series 
    coef = pd.DataFrame({
        "C_Fx": loads["Fx"] / (B * H),
        "C_Fy": loads["Fy"] / (D * H),
        "C_My": loads["My"] / (B * H**2),
        "C_Mx": loads["Mx"] / (D * H**2),
        "C_Mz": loads["Mz"] / (B * D * H),
    })
    # Peak coefficients 
    fs, scale, U_m, U_fs = 256, 300, 10, 35      # sampling rate, length scale, model & full-scale speeds
    lamT   = scale / (U_fs / U_m)                # time scale = 85.7
    T_avg  = 600 / lamT                          # 10 min full scale -> 7.0 s in the model
    blk_len = int(T_avg * fs)                    # samples per block = 1792
    n_blk   = len(coef) // blk_len               # number of complete blocks = 4
    dur     = len(coef) / fs                     # record length (s)

    # (a) Block maxima / minima
    blocks = coef.iloc[:n_blk*blk_len].to_numpy().reshape(n_blk, blk_len, -1)
    peak_max_block = pd.Series(blocks.max(axis=1).mean(axis=0), index=coef.columns)
    peak_min_block = pd.Series(blocks.min(axis=1).mean(axis=0), index=coef.columns)

    # (b) Gaussian peak factor (Davenport): mean ± g·σ
    mean, sigma = coef.mean(), coef.std(ddof=0)
    fl = coef - mean
    nu = ((fl.shift(1) < 0) & (fl >= 0)).iloc[1:].sum() / dur    # zero up-crossing rate (Hz)
    g  = np.sqrt(2*np.log(nu*T_avg)) + 0.5772/np.sqrt(2*np.log(nu*T_avg))

    peaks = pd.DataFrame({
        "mean": mean, "rms": sigma, "max": coef.max(), "min": coef.min(),
        "peak_max_block": peak_max_block, "peak_min_block": peak_min_block,
        "nu_Hz": nu, "g": g,
        "peak_max_gauss": mean + g*sigma, "peak_min_gauss": mean - g*sigma,
    }).round(4)
    print(peaks.to_string())

    