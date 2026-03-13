
import os

import warnings
warnings.filterwarnings("ignore", category=UserWarning)

import pandas as pd

lista_possibili_cartelle_lavoro = [
    '/media/daniele/Daniele2TB/test/sflocs',
    '/run/media/daniele.carnevale/Daniele2TB/test/sflocs',
]

cartella_lavoro = [x for x in lista_possibili_cartelle_lavoro if os.path.exists(x)][0]
os.chdir(cartella_lavoro)

if os.uname().nodename == 'skaftafell':
    cartella_main_output = cartella_lavoro
elif os.uname().nodename == '01588-lenovo.cfmi.arpal.org':
    cartella_main_output = cartella_lavoro

##############

from funzioni import f_plot_density
from funzioni import f_query

# %%

# coord = (6.0 - 0.75, 11 + 0.75, 42.5, 45.5)
coord = (5.9, 11.9, 42.65, 46.15) ### centrata su Genova
adesso = pd.Timestamp.now().tz_localize('Europe/Rome')
UTCoffset = int(adesso.utcoffset().total_seconds() / 3600) # in ore
freq = 1 # ora

for adesso in pd.date_range('2025-09-02 00:00:00', '2025-09-02 15:00:00', freq='10min'):

    ### Sulla meteo-dev c'è l'ora UTC
    # t1_UTC = (adesso - pd.Timedelta(hours=freq))
    # t2_UTC = adesso
    #
    # t1_locale = t1_UTC.tz_convert('Europe/Rome').tz_localize(None)
    # t2_locale = t2_UTC.tz_convert('Europe/Rome').tz_localize(None)
    # UTCoffset = int(t2_UTC.tz_convert('Europe/Rome').utcoffset().total_seconds() / 3600)
    #
    # t1_UTC = t1_UTC.tz_localize(None)
    # t2_UTC = t2_UTC.tz_localize(None)

    t1_locale = (adesso - pd.Timedelta(hours=freq)).tz_localize('Europe/Rome')
    t2_locale = adesso.tz_localize('Europe/Rome')

    t1_UTC = t1_locale.tz_convert('UTC').tz_localize(None)
    t2_UTC = t2_locale.tz_convert('UTC').tz_localize(None)

    t1_locale = t1_locale.tz_localize(None)
    t2_locale = t2_locale.tz_localize(None)

    cartella_output = f'{cartella_main_output}/{t2_UTC.year}/{t2_UTC.month:02d}/{t2_UTC.day:02d}'
    os.makedirs(cartella_output, exist_ok=True)
    nome_output = f'sflocs_dens{t2_UTC.hour:02d}{t2_UTC.minute:02d}'
    
    print(f'{t1_locale=}')
    print(f'{t2_locale=}\n')
    print(f'{t1_UTC=}')
    print(f'{t2_UTC=}\n')

    # if os.path.exists(f'{cartella_output}/{nome_output}.png'):
    #     continue

    print(f'Path finale: {cartella_output}/{nome_output}.png\n')

    ############

    df_query = f_query(coord, t1_UTC, t2_UTC)

    ############

    f_plot_density(df_query, coord, t2_locale, UTCoffset, freq, cartella_output, nome_output, './..')
    # sss

print('\n\nDone')
