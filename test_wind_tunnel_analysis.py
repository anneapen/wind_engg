
import wind_tunnel_analysis as wt_analysis
import pandas as pd
import numpy as np

def test_pressure_coefficient():
    Cp=wt_analysis.pressure_coefficient("wind_tunnel_dataset.csv")
    df = pd.read_csv("wind_tunnel_dataset.csv").set_index('time_s') 
    expected = df.drop(columns='q_ref_Pa').to_numpy() / \
               df['q_ref_Pa'].to_numpy()[:, None]

    np.testing.assert_allclose(Cp.to_numpy(), expected)

def test_Cp_statistics():
    Cp_stats=wt_analysis.Cp_statistics("wind_tunnel_dataset.csv",32,7)
    expected=pd.Series({'Cp_mean':0.1748,
                            'Cp_rms'         : 0.0922,
                            'Cp_max'         : 0.5230,
                            'Cp_min'        : -0.1532,
                            'skewness'      : 0.0319,
                            'kurtosis'       : 3.0025,
                            'g'              : 3.4991,
                            'Cp,peak,max'    : 0.4975,
                            'Cp,peak,min'    :-0.1478,
                            'Cp,block,max'   : 0.5075,
                            'Cp,block,min'  : -0.1338,})
    pd.testing.assert_series_equal(Cp_stats.loc['P001'].round(4),expected,check_names=False)

def test_coefficients():
    coeff_result=wt_analysis.coefficients("wind_tunnel_dataset.csv","tap_layout.csv",30,20,35,32,7)
    expected=pd.Series({'mean'              :1.0253,
                        'rms'             : 0.0913,
                        'max'              : 1.4097,
                        'min'              : 0.6378,
                        'peak_max_block'   : 1.3392,
                        'peak_min_block'   : 0.7284,
                        'g'                : 3.4110,
                        'peak_max_gauss'   : 1.3368,
                        'peak_min_gauss'   : 0.7138,})
    pd.testing.assert_series_equal(coeff_result.loc['C_Fx'].round(4),expected,check_names=False)

def test_storey_loads():
    storey_loads_result=wt_analysis.storey_loads("wind_tunnel_dataset.csv","tap_layout.csv",35)
    expected=pd.Series({'Fx_mean_kN'        : 53.38,
                        'Fx_rms_kN'          : 8.37,
                        'shear_mean_kN'    : 807.77,
                        'shear_rms_kN'      : 71.94,
                        'Fx_peak_kN'        : 82.67,
                        'shear_peak_kN'   : 1059.56,})
    pd.testing.assert_series_equal(storey_loads_result.loc[1].round(2),expected,check_names=False)
