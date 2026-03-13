
import os
import math
import cx_Oracle

import matplotlib
# matplotlib.use('Agg')

import numpy as np
import pandas as pd
import cartopy.crs as ccrs
import matplotlib.pyplot as plt

from PIL import Image

from scipy.ndimage import gaussian_filter
    
from matplotlib.colors import BoundaryNorm
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.colorbar import ColorbarBase

from cartopy.io.shapereader import Reader
from cartopy.feature import ShapelyFeature

from matplotlib import font_manager

def f_settaggio_db():
    dsnStr = cx_Oracle.makedsn('cfmi_db.regione.liguria.it', '1522', 'cfmi')
    connessione = cx_Oracle.connect(user='cmi', password='cmi', dsn=dsnStr)
    
    # cursore = connessione.cursor()

    return connessione

def f_query(coord, t1_UTC, t2_UTC):
    
    connessione = f_settaggio_db()
    
    query = f"""
    select
    to_char(DTRFSEC, 'YYYY-MM-DD HH24:MI:SS') as DTRFSEC,
    to_char(DT_INSERT, 'YYYY-MM-DD HH24:MI:SS') as DT_INSERT,
    lon/1e4 as lon,
    lat/1e4 as lat,
    intensity,
    commt
    
    from cfmi.lamps
    where DTRFSEC between to_date('{t1_UTC.strftime(format='%Y%m%d%H%M')}', 'YYYYMMDDHH24MI') AND to_date('{t2_UTC.strftime(format='%Y%m%d%H%M')}', 'YYYYMMDDHH24MI')
    and lon between {int(coord[0] * 10000)} and {int(coord[1] * 10000)} and lat between {int(coord[2] * 10000)} and {int(coord[3] * 10000)}
    and intensity>0
    
    order by DTRFSEC asc
    
    """
    
    df_query = pd.read_sql(query, con=connessione)
    df_query['DTRFSEC'] = pd.to_datetime(df_query['DTRFSEC'])
    df_query['DTRFSEC'] = df_query['DTRFSEC'].dt.tz_localize('UTC').dt.tz_convert('Europe/Rome').dt.tz_localize(None)

    return df_query


def f_plot(df_query, coord, t2_locale, UTCoffset, freq, cartella_output, nome_output, path_shapefile):
    
    font_files = font_manager.findSystemFonts(fontpaths=f'{path_shapefile}/NotesEsa_font')
    for font_file in font_files:
        font_manager.fontManager.addfont(font_file)
        
    plt.rc('font', family='NotesEsa', weight='normal', size=7)

    ############
    
    cmap = plt.cm.hsv
    cmaplist = [cmap(i) for i in range(cmap.N)]
    cmap = LinearSegmentedColormap.from_list('Custom cmap', cmaplist, cmap.N)
    bounds = np.arange(0, 24 + 1, 1)
    norm = BoundaryNorm(bounds, cmap.N)
    
    fig = plt.figure(figsize=(7, 4), facecolor='black')
    ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
    ax.set_facecolor('black')
    for spine in ax.spines.values():
        spine.set_edgecolor('white')
        
    ax.set_extent(coord)
    ax.set_aspect('auto', adjustable=None)
    fig.subplots_adjust(bottom=0.125) # Mi serve per forzare le dimensioni
    
    ax.add_feature(ShapelyFeature(Reader(f'{path_shapefile}/shapefile/gadm41_ITA_shp/gadm41_ITA_0.shp').geometries(), ccrs.PlateCarree(), facecolor='none', edgecolor='white', lw=0.4), alpha=1, zorder=0)
    ax.add_feature(ShapelyFeature(Reader(f'{path_shapefile}/shapefile/gadm41_ITA_shp/gadm41_ITA_1.shp').geometries(), ccrs.PlateCarree(), facecolor='none', edgecolor='white', lw=0.4), alpha=1, zorder=0)
    ax.add_feature(ShapelyFeature(Reader(f'{path_shapefile}/shapefile/gadm41_FRA_shp/gadm41_FRA_0.shp').geometries(), ccrs.PlateCarree(), facecolor='none', edgecolor='white', lw=0.3), alpha=1, zorder=0)
    
    ############
    
    for i, m in zip(['C', 'G'], ['v', 'o']):
        df_i = df_query[df_query['COMMT'] == i]
    
        lat = df_i['LON'].values
        lon = df_i['LAT'].values
        size_kA = df_i['INTENSITY'].clip(upper=50_000) / 1_000 # da A a kA
        size = size_kA / 2 # è equivalente  a "df_i['INTENSITY'] / 2_000" ma mi serve in 'intensita_legenda'
        
        # print(size.iloc[0:5])
        # print(df_i['INTENSITY'].iloc[0:5])
        # print()
        # print(df_i['INTENSITY'].describe())
        # print('\n\n')
    
        if not df_query.shape[0] == 0:
            ax.scatter(
                lat,
                lon,
                s=size,
                marker=m,
                edgecolors='white',
                linewidths=0.08,
                c=[x.hour for x in df_i['DTRFSEC']],
                transform=ccrs.PlateCarree(),
                cmap=cmap,
                norm=norm
            )
    
    ############
    
    intensita_legenda = (np.array([2.5, 7.5, 25]) * 2).astype(int)
    
    fig.legend(
        [plt.scatter([], [], s=x, marker='v', edgecolors='white', facecolors='none', linewidths=0.5) for x in intensita_legenda],
        ['', '', ''],
        # title="Intensità",
        # title_fontsize=7,
        loc='upper center',
        bbox_to_anchor=(0.73, 0.125),
        ncol=3,
        frameon=False,
        fontsize=7,
        borderpad=0.5,
        labelspacing=0.5,
        # handletextpad=0.8,
        columnspacing=0.4,
    )
    
    fig.legend(
        [plt.scatter([], [], s=x, marker='o', edgecolors='white', facecolors='none', linewidths=0.5) for x in intensita_legenda],
        ['', '', ''],
        loc='upper center',
        bbox_to_anchor=(0.73, 0.085),
        ncol=3,
        frameon=False,
        fontsize=7,
        borderpad=0.5,
        labelspacing=0.5,
        # handletextpad=0.8,
        columnspacing=0.4,
    )
    
    fig.text(0.8, 0.087, 'Cloud-to-cloud', fontsize=7, ha='left', va='center', color='white')
    fig.text(0.8, 0.047, 'Cloud-to-ground', fontsize=7, ha='left', va='center', color='white')
    
    fig.text(0.681, 0.012, str(intensita_legenda[0]), fontsize=6, ha='center', va='center', color='white')
    fig.text(0.725, 0.012, str(intensita_legenda[1]), fontsize=6, ha='center', va='center', color='white')
    fig.text(0.77, 0.012, f'≥ {str(intensita_legenda[2])} kA', fontsize=6, ha='center', va='center', color='white')
    
    plt.title('ARPAL CFMI-PC', weight='normal', loc='left', color='white')
    plt.title(f"{t2_locale.strftime(format='Ore %H:%M locali del %d-%m-%Y')}    UTC+{UTCoffset}", weight='normal', loc='right', color='white')
    
    cbar_ax = fig.add_axes([0.13, 0.04, 0.5, 0.04])
    cbar = ColorbarBase(
        cbar_ax,
        cmap=cmap,
        norm=norm,
        orientation='horizontal',
        spacing='uniform',
        drawedges=False)
    
    cbar.ax.tick_params(labelsize=6)
    cbar.ax.tick_params(colors='white', labelcolor='white', which='both')
    for spine in cbar.ax.spines.values():
        spine.set_edgecolor('white')
        
    ticklabels = list(bounds)
    ticklabels[-1] = '0 locali'
    cbar.set_ticklabels(ticklabels)
    cbar.ax.set_title(f"AM-LAMPS Fulmini caduti nelle {freq} ore precedenti alle {t2_locale.strftime('%H:%M')}", fontsize=6, pad=3, color='white')

    sp = fig.subplotpars
    print()
    print("left:", sp.left)
    print("right:", sp.right)
    print("bottom:", sp.bottom)
    print("top:", sp.top)
    print("wspace:", sp.wspace)
    print("hspace:", sp.hspace)
    
    print("BACKEND:", matplotlib.get_backend())
    print("FIGSIZE:", fig.get_size_inches())
    print("DPI:", fig.dpi)
    print("subplotpars:", vars(fig.subplotpars))
    print()

    plt.savefig(f"{cartella_output}/{nome_output}.png", dpi=200, format='png', bbox_inches='tight')
    # plt.show()
    plt.close()
    
    img = Image.open(f"{cartella_output}/{nome_output}.png").convert('RGB')
    img.save(f"{cartella_output}/{nome_output}.png", quality=30, optimize=True)
    
    
def f_plot_density(df_query, coord, t2_locale, UTCoffset, freq, cartella_output, nome_output, path_shapefile):
    
    font_files = font_manager.findSystemFonts(fontpaths=f'{path_shapefile}/NotesEsa_font')
    for font_file in font_files:
        font_manager.fontManager.addfont(font_file)
        
    plt.rc('font', family='NotesEsa', weight='normal', size=7)

    ############    
    
    cmap = plt.cm.turbo
    cmaplist = [cmap(i) for i in range(cmap.N)]
    cmap = LinearSegmentedColormap.from_list('Custom cmap', cmaplist, cmap.N)
    # bounds = np.arange(5, 300 + 5, 5)
    bounds = np.arange(5, 100 + 5, 5)
    norm = BoundaryNorm(bounds, cmap.N)
    
    ### Parametri
    scal_km = 2.5
    sigma = 0.5
    soglia_minima_fulmini = 5
    
    delta_lat = scal_km / 111.32 # km/km
    delta_lon = scal_km / 111.32 * math.cos(math.radians(coord[3] - coord[2]))
    
    coord_lat_fulmini = np.arange(coord[2], coord[3] + delta_lat, delta_lat)[::-1]
    coord_lon_fulmini = np.arange(coord[0], coord[1] + delta_lon, delta_lon)
    
    mesh_lon_fulmini, mesh_lat_fulmini = np.meshgrid(coord_lon_fulmini, coord_lat_fulmini)
    griglia_fulmini = np.full(mesh_lon_fulmini.shape, 0)
    
    for lat, lon in zip(df_query['LAT'].tolist(), df_query['LON'].tolist()):
        distanze = (np.abs(mesh_lon_fulmini - lon) + np.abs(mesh_lat_fulmini - lat))
        ind = np.where(distanze == np.min(distanze))
    
        if np.isnan(griglia_fulmini[ind]):
            griglia_fulmini[ind] = 0
            griglia_fulmini[ind] = griglia_fulmini[ind] + 1
        else:
            griglia_fulmini[ind] = griglia_fulmini[ind] + 1
    
    griglia_fulmini = gaussian_filter(griglia_fulmini.astype(float), sigma=sigma)
    griglia_fulmini = np.where(griglia_fulmini <= soglia_minima_fulmini, np.nan, griglia_fulmini)
    
    fig = plt.figure(figsize=(7, 4), facecolor='black')
    ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
    ax.set_facecolor('black')
    for spine in ax.spines.values():
        spine.set_edgecolor('white')
        
    ax.set_extent(coord)
    ax.set_aspect('auto', adjustable=None)
    fig.subplots_adjust(bottom=0.125) # Mi serve per forzare le dimensioni
    
    ax.add_feature(ShapelyFeature(Reader(f'{path_shapefile}/shapefile/gadm41_ITA_shp/gadm41_ITA_0.shp').geometries(), ccrs.PlateCarree(), facecolor='none', edgecolor='white', lw=0.4), alpha=1, zorder=9)
    ax.add_feature(ShapelyFeature(Reader(f'{path_shapefile}/shapefile/gadm41_ITA_shp/gadm41_ITA_1.shp').geometries(), ccrs.PlateCarree(), facecolor='none', edgecolor='white', lw=0.4), alpha=1, zorder=9)
    ax.add_feature(ShapelyFeature(Reader(f'{path_shapefile}/shapefile/gadm41_FRA_shp/gadm41_FRA_0.shp').geometries(), ccrs.PlateCarree(), facecolor='none', edgecolor='white', lw=0.3), alpha=1, zorder=9)
    
    ############
    
    ax.contourf(
        mesh_lon_fulmini,
        mesh_lat_fulmini,
        griglia_fulmini,
        transform=ccrs.PlateCarree(),
        cmap=cmap,
        norm=norm,
        alpha=0.9
    )

    ax.contour(
        mesh_lon_fulmini,
        mesh_lat_fulmini,
        griglia_fulmini,
        transform=ccrs.PlateCarree(),
        cmap=cmap,
        norm=norm,
        linewidths=0.6,
        alpha=1
    )        
    
    plt.title('ARPAL CFMI-PC', weight='normal', loc='left', color='white')
    plt.title(f"{t2_locale.strftime(format='Ore %H:%M locali del %d-%m-%Y')}    UTC+{UTCoffset}", weight='normal', loc='right', color='white')
    
    cbar_ax = fig.add_axes([0.15625, 0.04, 0.7, 0.04])
    cbar = ColorbarBase(
        cbar_ax,
        cmap=cmap,
        norm=norm,
        orientation='horizontal',
        spacing='uniform',
        drawedges=False
    )
    
    cbar.ax.tick_params(labelsize=6)
    cbar.ax.tick_params(colors='white', labelcolor='white', which='both')
    for spine in cbar.ax.spines.values():
        spine.set_edgecolor('white')
        
    ticklabels = [x for x in list(bounds) if x % 5 == 0 and x % 2 == 0 and int(str(x)[:-1]) % 2 == 0]
    ticklabels.insert(0, 5)
    cbar.set_ticks(ticklabels)
    cbar.set_ticklabels(ticklabels)
    if freq == 1:
        cbar.ax.set_title(f"AM-LAMPS Densità di fulmini caduti nell'ora precedente alle {t2_locale.strftime('%H:%M')} [{scal_km}x{scal_km} km]", fontsize=6, pad=3, color='white')
    else:
        cbar.ax.set_title(f"AM-LAMPS Densità di fulmini caduti nelle {freq} ore precedenti alle {t2_locale.strftime('%H:%M')} [{scal_km}x{scal_km} km]", fontsize=6, pad=3, color='white')
    
    plt.savefig(f"{cartella_output}/{nome_output}.png", dpi=200, format='png', bbox_inches='tight')
    # plt.show()
    plt.close()
    
    img = Image.open(f"{cartella_output}/{nome_output}.png").convert('RGB')
    img.save(f"{cartella_output}/{nome_output}.png", quality=30, optimize=True)
