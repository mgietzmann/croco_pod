# Daily tidal range at three places from the FES constituents (spring/neap timing for April 2022),
# and a check of the synthesis against 04a sea level at Seldovia (surf records start at 01:00: best lag -1 h).
import netCDF4 as nc, numpy as np, datetime as dt
d=nc.Dataset('/workspaces/croco_pod/sims/gulf_2km_apr/01_tides/croco_tide_fes2022.nc'); d.set_auto_mask(False)
g=nc.Dataset('/workspaces/croco_pod/sims/gulf_2km_apr/00_grid_rest/croco_grd.nc'); g.set_auto_mask(False)
lat,lon,m=g['lat_rho'][:],g['lon_rho'][:],g['mask_rho'][:]
P=d['tide_period'][:]; A=d['tide_Eamp'][:]; F=d['tide_Ephase'][:]
t0=(dt.datetime(2022,3,31)-dt.datetime(1900,1,1)).total_seconds()/3600
t=t0+np.arange(0,35*24,0.25)
for name,la,lo in (('Anchorage',61.24,-149.95),('Seldovia',59.44,-151.72),('Cordova flats',60.40,-145.50)):
    dd=(lat-la)**2+((lon-lo)*np.cos(np.radians(la)))**2+(m<1)*9
    j,i=np.unravel_index(dd.argmin(),dd.shape)
    h=sum(A[k,j,i]*np.cos(2*np.pi*t/P[k]-np.radians(F[k,j,i])) for k in range(len(P)))
    days=(t-t0)/24; rng=[]
    for D in range(1,34):
        s=(days>=D)&(days<D+1); rng.append((D,h[s].max()-h[s].min()))
    top=sorted(rng,key=lambda x:-x[1])[:6]
    r=dict(rng)
    print(name,'daily range Apr 1-4: %s'%[round(r[D],2) for D in (1,2,3,4)],
          '| max over month: '+', '.join(f'Apr {D}: {v:.2f}' if D<=30 else f'May {D-30}: {v:.2f}' for D,v in sorted(top)))
    print('   all:',' '.join(f'{v:.1f}' for D,v in rng))
s=nc.Dataset('/workspaces/croco_pod/sims/gulf_2km_apr/04_rivers/04a_rivers/croco_surf.nc'); s.set_auto_mask(False)
la,lo=59.44,-151.72
dd=(lat-la)**2+((lon-lo)*np.cos(np.radians(la)))**2+(m<1)*9; j,i=np.unravel_index(dd.argmin(),dd.shape)
z=s['zeta'][:,j,i]; th=t0+24+np.arange(len(z))  # hourly from Apr 1 00:00 (t0 = Mar 31)
h=sum(A[k,j,i]*np.cos(2*np.pi*th/P[k]-np.radians(F[k,j,i])) for k in range(len(P)))
z=z-z.mean(); sel=slice(24,None)
print('Seldovia model vs FES synthesis, hours 24-71: corr %.3f, range %.2f vs %.2f'%(np.corrcoef(z[sel],h[sel])[0,1],np.ptp(z[sel]),np.ptp(h[sel])))
tt=s['time'][:] if 'time' in s.variables else s['scrum_time'][:]
print('surf time[0:3] (s):',tt[:3])
best=max(((np.corrcoef(z[24:],np.roll(h,L)[24:])[0,1],L) for L in range(-6,7)))
print('best lag (h): %d corr %.3f'%(best[1],best[0]))
