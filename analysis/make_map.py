import warnings; warnings.filterwarnings('ignore')
import geopandas as gpd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
w=gpd.read_file(gpd.datasets.get_path('naturalearth_lowres'))
ng=w[w.name=='Nigeria']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9})
fig,ax=plt.subplots(figsize=(6.2,5.2))
w.plot(ax=ax,color='#eeeeee',edgecolor='#bbbbbb',lw=0.6)
ng.plot(ax=ax,color='#dbe8f7',edgecolor='#666666',lw=1)
pts=[('A','Kebbi (A)\n12.45°N, 4.20°E',4.20,12.45,(0.35,0.45)),('B','Rivers (B)\n4.85°N, 6.90°E',6.90,4.85,(0.35,-0.6)),('C','Ogun (C)\n7.00°N, 3.45°E',3.45,7.00,(0.35,-0.35))]
for c,lab,x,y,(dx,dy) in pts:
    ax.plot(x,y,'o',ms=8,color='#f47230',mec='white',mew=1.5,zorder=5)
    ax.text(x+dx,y+dy,lab,fontsize=8.5,color='#191919',zorder=6)
for n,x,y in [('NIGER',8.5,14.6),('BENIN',1.6,9.8),('CAMEROON',12.2,6.2),('CHAD',14.6,11.2)]:
    ax.text(x,y,n,fontsize=7,color='#888888',ha='center')
ax.text(8.0,9.3,'NIGERIA',fontsize=10,color='#444444',ha='center',fontweight='bold')
ax.set_xlim(1.0,15.2); ax.set_ylim(3.6,14.6); ax.set_aspect('equal')
ax.set_xlabel('Longitude (°E)'); ax.set_ylabel('Latitude (°N)')
for s in ['top','right']: ax.spines[s].set_visible(False)
ia=fig.add_axes([0.70,0.66,0.22,0.27]); af=w[w.continent=='Africa']
af.plot(ax=ia,color='#eeeeee',edgecolor='#bbbbbb',lw=0.3); ng.plot(ax=ia,color='#257de0')
ia.set_xticks([]); ia.set_yticks([]); ia.set_xlim(-19,52); ia.set_ylim(-36,38)
fig.savefig('../figures/Fig1_map.png',dpi=300,bbox_inches='tight'); print('ok')
