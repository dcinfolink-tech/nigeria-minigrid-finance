import json, csv, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.edgecolor':'#999999',
  'axes.labelcolor':'#191919','xtick.color':'#666666','ytick.color':'#666666','axes.spines.top':False,'axes.spines.right':False})
BLUE,ORANGE,AQUA,YELLOW='#257de0','#f47230','#00b894','#f2a600'
GRID='#e6e6e6'
NAME={'A':'Kebbi (A)','B':'Rivers (B)','C':'Ogun (C)'}
R='../results/'
D=json.load(open('../outputs/dispatch.json'))
CL=json.load(open('../inputs/cloud_factors.json'))
# ---------- Fig 1: dispatch, dullest month per site ----------
fig,axs=plt.subplots(3,2,figsize=(7.2,7.6),sharex=True)
months=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
pick={}
for i,c in enumerate('ABC'):
    # month with lowest monthly sunshine on normal days -> use rep-day GHI totals
    tot={}
    for m in range(1,13):
        tot[m]=sum(D[c]['%d|norm|%d'%(m,h)]['pv']+D[c]['%d|norm|%d'%(m,h)]['cu'] for h in range(1,25))
    m=min(tot,key=tot.get); pick[c]=m
    for j,d in enumerate(['norm','cloud']):
        ax=axs[i,j]; H=list(range(1,25))
        g=lambda k:[D[c]['%d|%s|%d'%(m,d,h)][k] for h in H]
        pv,dis,dg,ch=g('pv'),g('dis'),g('dg'),g('ch')
        load=[pv[k]+dis[k]+dg[k]+g('un')[k]-ch[k] for k in range(24)]
        x=[h-0.5 for h in H]
        ax.bar(x,pv,width=0.9,color=BLUE,label='PV to load and battery')
        ax.bar(x,dis,width=0.9,bottom=pv,color=AQUA,label='Battery discharge')
        ax.bar(x,dg,width=0.9,bottom=[pv[k]+dis[k] for k in range(24)],color=ORANGE,label='Diesel')
        ax.bar(x,[-v for v in ch],width=0.9,color=AQUA,alpha=0.45,hatch='////',edgecolor='white',linewidth=0,label='Battery charge')
        ax.step([0]+H,[load[0]]+load,where='pre',color='#191919',lw=1.6,label='Demand')
        ax.axhline(0,color='#999999',lw=0.8); ax.grid(axis='y',color=GRID,lw=0.6); ax.set_axisbelow(True)
        ax.set_xlim(0,24); ax.set_xticks([0,6,12,18,24])
        ax.set_title(f"{NAME[c]}, {months[m-1]}, {'normal' if d=='norm' else 'cloudy'} day",fontsize=9,loc='left',color='#191919')
        if j==0: ax.set_ylabel('kW')
for ax in axs[2]: ax.set_xlabel('Hour of day')
h,l=axs[0,0].get_legend_handles_labels()
fig.legend(h,l,loc='lower center',ncol=5,frameon=False,fontsize=8)
fig.tight_layout(rect=(0,0.04,1,1)); fig.savefig('../figures/Fig1_dispatch.png',dpi=300); plt.close()
print('dispatch months',pick)
# ---------- Fig 3: finance ----------
F=[r for r in csv.DictReader(open(R+'finance_results.csv'))]
val=lambda c,p,k: float([r for r in F if r['Community']==c and r['Package']==p][0][k])
fig,axs=plt.subplots(1,2,figsize=(7.2,3.2))
pk=[('COM','Commercial (COM)',BLUE,None),('PBG','COM + $600 grant (PBG)',BLUE,'////'),('DFI','Concessional (DFI)',ORANGE,None),('BLEND','DFI + $600 grant (BLEND)',ORANGE,'////')]
w=0.2
for k,(p,lab,col,hat) in enumerate(pk):
    xs=[i+(k-1.5)*w for i in range(3)]
    ys=[val(c,p,'Net_LCOE') for c in 'ABC']
    axs[0].bar(xs,ys,width=w*0.9,color=col if not hat else 'white',edgecolor=col,hatch=hat,lw=1.2 if hat else 0,label=lab)
    for x,y in zip(xs,ys): axs[0].text(x,y+0.01,f'{y:.2f}',ha='center',fontsize=6.5,color='#191919')
for t,lab in [(0.153,'Band A $0.153'),(0.30,'Floor $0.30')]:
    axs[0].hlines(t,-0.5,2.5,color='#666666',lw=0.8,ls='--'); axs[0].text(2.53,t,lab,fontsize=6.5,color='#666666',ha='left',va='center')
axs[0].set_xticks(range(3)); axs[0].set_xticklabels([NAME[c] for c in 'ABC']); axs[0].set_ylabel('LCOE net of grant ($/kWh)')
axs[0].set_title('(a) Cost of electricity',loc='left',fontsize=9,pad=34); axs[0].grid(axis='y',color=GRID,lw=0.6); axs[0].set_axisbelow(True)
for k,(p,lab,col) in enumerate([('COM','Commercial (COM)',BLUE),('DFI','Concessional (DFI)',ORANGE)]):
    xs=[i+(k-0.5)*0.3 for i in range(3)]; ys=[val(c,p,'DGshare') for c in 'ABC']
    axs[1].bar(xs,ys,width=0.27,color=col,label=lab)
    for x,y in zip(xs,ys): axs[1].text(x,y+0.8,f'{y:.1f}',ha='center',fontsize=7)
axs[1].set_xticks(range(3)); axs[1].set_xticklabels([NAME[c] for c in 'ABC']); axs[1].set_ylabel('Diesel share of supply (%)')
axs[1].set_title('(b) Optimal design',loc='left',fontsize=9,pad=34); axs[1].grid(axis='y',color=GRID,lw=0.6); axs[1].set_axisbelow(True)
axs[0].set_xlim(-0.5,3.05); axs[0].set_ylim(0,0.7); axs[0].legend(frameon=False,fontsize=6.5,loc='lower left',ncol=2,bbox_to_anchor=(0,1.06)); axs[1].legend(frameon=False,fontsize=6.5,loc='lower left',ncol=2,bbox_to_anchor=(0,1.06))
fig.tight_layout(); fig.savefig('../figures/Fig2_finance.png',dpi=300); plt.close()
# ---------- Fig 4: grant needed ----------
fig,ax=plt.subplots(figsize=(7.2,3.0))
bars=[('COM','GrantNeeded_T1','COM, to $0.153',BLUE,None),('DFI','GrantNeeded_T1','DFI, to $0.153',ORANGE,None),('COM','GrantNeeded_T2','COM, to $0.30',BLUE,'////'),('DFI','GrantNeeded_T2','DFI, to $0.30',ORANGE,'////')]
for k,(p,key,lab,col,hat) in enumerate(bars):
    xs=[i+(k-1.5)*w for i in range(3)]; ys=[val(c,p,key) for c in 'ABC']
    ax.bar(xs,ys,width=w*0.9,color=col if not hat else 'white',edgecolor=col,hatch=hat,lw=1.2 if hat else 0,label=lab)
    top=[max(y,val(c,p,'CAPEX0')/{'A':350,'B':500,'C':750}[c]) if key=='GrantNeeded_T1' and abs(val(c,p,'CAPEX0')/{'A':350,'B':500,'C':750}[c]-y)<60 else y for c,y in zip('ABC',ys)]
    for x,y,t in zip(xs,ys,top): ax.text(x,t+(28 if t>y else 15),f'{y:.0f}',ha='center',fontsize=6.5,color='#191919')
HHn={'A':350,'B':500,'C':750}
for k,p in [(0,'COM'),(1,'DFI')]:
    xs=[i+(k-1.5)*w for i in range(3)]; ys=[val(c,p,'CAPEX0')/HHn[c] for c in 'ABC']
    ax.scatter(xs,ys,marker='_',s=260,color='#191919',linewidths=2,zorder=5,label='Up-front cost per connection' if k==0 else None)
ax.axhline(600,color='#666666',ls='--',lw=0.8); ax.text(2.6,600,'DARES\ngrant $600',fontsize=7,color='#666666',ha='left',va='center')
ax.set_xlim(-0.5,3.0); ax.set_xticks(range(3)); ax.set_xticklabels([NAME[c] for c in 'ABC']); ax.set_ylabel('Grant needed ($ per connection)')
ax.grid(axis='y',color=GRID,lw=0.6); ax.set_axisbelow(True); ax.legend(frameon=False,fontsize=7,ncol=5,loc='upper left',bbox_to_anchor=(0,1.14))
fig.tight_layout(); fig.savefig('../figures/Fig3_grant.png',dpi=300); plt.close()
# ---------- Fig 5: tornado ----------
LAB={'fuel':'Diesel price','battery':'Battery cost','pv':'PV cost','irrad':'Irradiance','discount':'Discount rate','subsidy':'Capital subsidy','demand':'Demand','opex':'Operating overhead','dist':'Distribution cost'}
fig,axs=plt.subplots(1,3,figsize=(7.2,3.4),sharex=False)
swings={}
for ax,c in zip(axs,'ABC'):
    S=list(csv.DictReader(open(R+f'sensitivity_results_{c}.csv')))
    base=float([r for r in S if r['Parameter']=='baseline'][0]['LCOE'])
    rows=[]
    for p in LAB:
        lo=float([r for r in S if r['Parameter']==p and r['Level']=='low'][0]['LCOE'])
        hi=float([r for r in S if r['Parameter']==p and r['Level']=='high'][0]['LCOE'])
        rows.append((p,lo,hi,abs(hi-lo)))
    rows.sort(key=lambda r:r[3]); swings[c]=[(r[0],round(r[3],3)) for r in rows[::-1]]
    for y,(p,lo,hi,s) in enumerate(rows):
        ax.barh(y,lo-base,left=base,color=BLUE,height=0.6)
        ax.barh(y,hi-base,left=base,color=ORANGE,height=0.6)
    ax.axvline(base,color='#191919',lw=0.9)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([LAB[r[0]] for r in rows] if c=='A' else [LAB[r[0]] for r in rows],fontsize=7)
    ax.set_title(f'{NAME[c]}, base {base:.3f}',loc='left',fontsize=8.5); ax.set_xlabel('LCOE ($/kWh)'); ax.grid(axis='x',color=GRID,lw=0.6); ax.set_axisbelow(True)
fig.legend([Patch(color=BLUE),Patch(color=ORANGE)],['Low value of parameter','High value of parameter'],loc='lower center',ncol=2,frameon=False,fontsize=8)
fig.tight_layout(rect=(0,0.06,1,1)); fig.savefig('../figures/Fig4_tornado.png',dpi=300); plt.close()
print(json.dumps(swings))
