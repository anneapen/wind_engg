import pandas as pd
import numpy as np
from scipy import signal
import matplotlib.pyplot as plt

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

def coefficients(wind_tunnel_data:str,tap_layout:str,B:float,D:float,H:float,rec_length:float,T_model:float):
    """
    Returns the force coefficients and moment coefficients
    wind_tunnel_data-filename of the wind tunnel data in csv format
    tap_layout-tap layout filename
    B, D, H = full-scale building dimensions (m)
    rec_length=how long the wind tunnel testing lasted (in seconds)
    T_model=Model time in seconds(full scale time=model time*time ratio)
                Time ratio=Length ratio/Velocity ratio
    """
    df = pd.read_csv(wind_tunnel_data).set_index("time_s")
    df= df.drop(columns='q_ref_Pa').div(df['q_ref_Pa'], axis=0)
    df_cp=df.copy()
    taps_df = pd.read_csv(tap_layout).set_index("tap_id")

    # Force per tap
    A = taps_df["trib_area_m2"]
    fx = -df_cp * (taps_df["nx"] * A)                       
    fy = -df_cp * (taps_df["ny"] * A)
    
    # Sum over taps -> load time series
    loads = pd.DataFrame({
        "Fx": fx.sum(axis=1),
        "Fy": fy.sum(axis=1),
        "My":  (fx * taps_df["z_m"]).sum(axis=1),
        "Mx": -(fy * taps_df["z_m"]).sum(axis=1),
        "Mz":  (fy * taps_df["x_m"] - fx * taps_df["y_m"]).sum(axis=1),})
    
    # Non-dimensional coefficient time series 
    coef = pd.DataFrame({
        "C_Fx": loads["Fx"] / (B * H),
        "C_Fy": loads["Fy"] / (D * H),
        "C_My": loads["My"] / (B * H**2),
        "C_Mx": loads["Mx"] / (D * H**2),
        "C_Mz": loads["Mz"] / (B * D * H)})
    
    # Peak coefficients
    # (a) Block maxima / minima
    N_blocks=int(rec_length/T_model)
    
    block_max = pd.DataFrame([
        coef.loc[
            (coef.index >= i * 7) &
            (coef.index < (i + 1) * 7)
        ].max()
        for i in range(N_blocks)
    ])
    
    block_min = pd.DataFrame([
        coef.loc[
            (coef.index >= i * 7) &
            (coef.index < (i + 1) * 7)
        ].min()
        for i in range(N_blocks)
    ])
    
    # (b) Gaussian peak factor (Davenport): mean ± g·σ
    mean, sigma = coef.mean(), coef.std(ddof=0)
    fl = coef - mean
    nu = ((fl.shift(1) < 0) & (fl >= 0)).iloc[1:].sum() / rec_length    # zero up-crossing rate (Hz)
    g  = np.sqrt(2*np.log(nu*T_model)) + 0.5772/np.sqrt(2*np.log(nu*T_model))
    peak_max_gauss= mean + g*sigma
    peak_min_gauss= mean - g*sigma
    
    coefficients = pd.DataFrame({
        "mean": mean, "rms": sigma, "max": coef.max(), "min": coef.min(),
        "peak_max_block": block_max.mean(), "peak_min_block": block_min.mean(), "g": g,
        "peak_max_gauss": peak_max_gauss, "peak_min_gauss": peak_min_gauss,
    }).round(4)
    return coefficients

def storey_loads(wind_tunnel_data:str,tap_layout:str,Vh:float):
    """
    Returns the storey forces and shear forces
    where:
    wind_tunnel_data-filename of the wind tunnel data in csv format
    tap_layout-tap layout filename
    Vh-design wind speed,m/s(full scale)
    """
    
    df = pd.read_csv(wind_tunnel_data).set_index("time_s")
    df= df.drop(columns='q_ref_Pa').div(df['q_ref_Pa'], axis=0)
    df_cp=df.copy()
    taps_df = pd.read_csv(tap_layout).set_index("tap_id")
    
    A = taps_df["trib_area_m2"]
    fx = -df_cp * (taps_df["nx"] * A)
    
    q_fs = 0.5 * 1.225 * Vh**2                     
    storey_fx = fx.T.groupby(taps_df["level"]).sum().T * q_fs / 1000   # kN, columns = storey 1..10
    shear = storey_fx.iloc[:, ::-1].cumsum(axis=1).iloc[:, ::-1]    # cumulative from roof down
    
    storey_loads = pd.DataFrame({
        "Fx_mean_kN": storey_fx.mean(),
        "Fx_rms_kN":  storey_fx.std(ddof=0),
        "shear_mean_kN": shear.mean(),
        "shear_rms_kN": shear.std(ddof=0), })
    #Taking g=3.5
    storey_loads["Fx_peak_kN"]  = storey_loads["Fx_mean_kN"] + 3.5 * storey_loads["Fx_rms_kN"]
    storey_loads["shear_peak_kN"] = storey_loads["shear_mean_kN"] + 3.5 *storey_loads["shear_rms_kN"]
    return storey_loads.round(2)

def welch_spectra(wind_tunnel_data:str,tap_layout:str,B:float,D:float,H:float,fs:float,nperseg:float):
    """
    Returns the welch sprectra for the wind tunnel data
    where:
    wind_tunnel_data-filename of the wind tunnel data in csv format
        tap_layout-tap layout filename
        B, D, H = full-scale building dimensions (m)
        fs=sampling frequency (Hz)
        npergeg=segment length
    """
    df=pd.read_csv(wind_tunnel_data)
    df=df.set_index('time_s')
    df= df.drop(columns='q_ref_Pa').div(df['q_ref_Pa'], axis=0)
    df_cp=df.copy()
    
    tap_layout_df=pd.read_csv(tap_layout)
    taps_df=tap_layout_df.set_index('tap_id')
    
    A = taps_df["trib_area_m2"]
    fx = -df_cp * (taps_df["nx"] * A)                       
    fy = -df_cp * (taps_df["ny"] * A)
    
    loads = pd.DataFrame({
        "Fx": fx.sum(axis=1),
        "Fy": fy.sum(axis=1),
        "My":  (fx * taps_df["z_m"]).sum(axis=1),
        "Mx": -(fy * taps_df["z_m"]).sum(axis=1),
        "Mz":  (fy * taps_df["x_m"] - fx * taps_df["y_m"]).sum(axis=1),})
    
    coef = pd.DataFrame({
        "C_Fx": loads["Fx"] / (B * H),
        "C_Fy": loads["Fy"] / (D * H),
        "C_My": loads["My"] / (B * H**2),
        "C_Mx": loads["Mx"] / (D * H**2),
        "C_Mz": loads["Mz"] / (B * D * H)})

    x = coef["C_Fy"].values
    f, S = signal.welch(x - x.mean(), fs=fs,nperseg=nperseg)
     #signal.welch() uses detrend='constant' by default, which removes the mean of each segment. 
     # Therefore, explicitly subtracting the overall mean is generally unnecessary.
    plt.loglog(f[1:], S[1:])
    plt.xlabel("Frequency (Hz, model)"); plt.ylabel("PSD of C_Fy")
    plt.show()
