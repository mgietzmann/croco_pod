# Daily tidal range at three places from the FES constituents (spring/neap timing for November 2022).
# Copy of sims/gulf_2km_mar/01_tides/springs.py with November dates; the check against a model run is left out
# (no November run yet; April's check: corr 0.991 at Seldovia).
import netCDF4 as nc, numpy as np, datetime as dt
d=nc.Dataset('/workspaces/croco_pod/sims/gulf_2km_nov/01_tides/croco_tide_fes2022.nc'); d.set_auto_mask(False)
g=nc.Dataset('/workspaces/croco_pod/sims/gulf_2km_nov/00_grid_rest/croco_grd.nc'); g.set_auto_mask(False)
lat,lon,m=g['lat_rho'][:],g['lon_rho'][:],g['mask_rho'][:]
P=d['tide_period'][:]; A=d['tide_Eamp'][:]; F=d['tide_Ephase'][:]
t0=(dt.datetime(2022,11,1)-dt.datetime(1900,1,1)).total_seconds()/3600
t=t0+np.arange(0,30*24,0.25)
for name,la,lo in (('Anchorage',61.24,-149.95),('Seldovia',59.44,-151.72),('Cordova flats',60.40,-145.50)):
    dd=(lat-la)**2+((lon-lo)*np.cos(np.radians(la)))**2+(m<1)*9
    j,i=np.unravel_index(dd.argmin(),dd.shape)
    h=sum(A[k,j,i]*np.cos(2*np.pi*t/P[k]-np.radians(F[k,j,i])) for k in range(len(P)))
    days=(t-t0)/24
    rng=[(D+1,np.ptp(h[(days>=D)&(days<D+1)])) for D in range(30)]
    print(f'{name}:',' '.join(f'{D}:{v:.1f}' for D,v in rng))
