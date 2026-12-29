
import wind_tunnel_analysis as wt_analysis
import pandas as pd
import numpy as np

def test_pressure_coefficient():
    Cp=wt_analysis.pressure_coefficient("wind_tunnel_dataset.csv")
    df = pd.read_csv("wind_tunnel_dataset.csv").set_index('time_s') 
    expected = df.drop(columns='q_ref_Pa').to_numpy() / \
               df['q_ref_Pa'].to_numpy()[:, None]

    np.testing.assert_allclose(Cp.to_numpy(), expected)