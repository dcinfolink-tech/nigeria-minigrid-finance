const fs=require('fs');
const {Document,Packer,Paragraph,TextRun,Table,TableRow,TableCell,WidthType,BorderStyle,AlignmentType,ImageRun,PageOrientation,PageBreak,ShadingType}=require('docx');
const T=JSON.parse(fs.readFileSync('../outputs/tables.json','utf8'));
const W=13958; // A4 landscape text width with 1in margins: 16838-2*1440
const FONT='Times New Roman';
const none={style:BorderStyle.NONE,size:0,color:'FFFFFF'};
const rule={style:BorderStyle.SINGLE,size:8,color:'000000'};
function tbl(rows,widths){
  const sum=widths.reduce((a,b)=>a+b,0); widths=widths.map(w=>Math.round(w*W/sum)); widths[widths.length-1]+=W-widths.reduce((a,b)=>a+b,0);
  return new Table({width:{size:W,type:WidthType.DXA},columnWidths:widths,
    rows:rows.map((r,i)=>new TableRow({tableHeader:i==0,cantSplit:true,children:r.map((v,j)=>new TableCell({width:{size:widths[j],type:WidthType.DXA},
      borders:{top:i==0?rule:none,bottom:(i==0||i==rows.length-1)?rule:none,left:none,right:none},
      margins:{top:30,bottom:30,left:60,right:60},
      children:[new Paragraph({alignment:j==0?AlignmentType.LEFT:AlignmentType.CENTER,children:[new TextRun({text:String(v),font:FONT,size:18,bold:i==0})]})]}))}))});
}
const cap=(t)=>{const k=t.search(/\d\./)+2;return new Paragraph({spacing:{before:240,after:120},keepNext:true,children:[new TextRun({text:t.slice(0,k),bold:true,font:FONT,size:22}),new TextRun({text:t.slice(k),font:FONT,size:22})]});};
const note=(t)=>new Paragraph({spacing:{before:80,after:200},children:[new TextRun({text:t,font:FONT,size:18,italics:false})]});
const pb=()=>new Paragraph({children:[new PageBreak()]});
const img=(f,w,h)=>new Paragraph({alignment:AlignmentType.CENTER,children:[new ImageRun({type:'png',data:fs.readFileSync(f),transformation:{width:w,height:h}})]});

const T8=[['Study','Setting','Method','LCOE reported','Finance treatment','Main point for this study'],
['ESMAP (2019)','Selected solar and solar-hybrid mini-grids, Africa and Asia','Project cost analysis','$0.55–0.85/kWh (median $0.66) at 22% load factor','As reported by projects','Higher load factor cuts LCOE by 25–37%'],
['Frankfurt School–UNEP Centre (2015)','Isolated grids, several countries','Fixed hybrid design, cash-flow model','$0.38–0.51/kWh at two sites (private finance)','5% public vs private finance','Financing decides whether hybridisation pays; design held fixed across finance cases'],
['Husein et al. (2024)','22,696 population clusters, Nigeria','Geospatial least-cost planning','0.27–0.31 EUR/kWh average under incentives','Concessional loans, capital subsidy, productive-use finance','Incentives raise the share of clusters served by mini-grids'],
['Lewis et al. (2024)','Rural community, north-east Nigeria','HOMER','$0.093/kWh','Single discount rate','Shows the spread of LCOEs reported for Nigeria'],
['Nair (2026), preprint','Off-grid community, Kenya','Multi-objective design and dispatch','$0.184/kWh, 97% renewable','Interest-rate sensitivity','LCOE most sensitive to the interest rate'],
['This study','Three archetypes, Nigeria','MILP, sizing and dispatch together','$0.35–0.46/kWh at 12%; $0.34–0.60/kWh across packages; $0.18–0.30/kWh net of the $600 grant','WACC 11.5–20.2%, DARES grant, design optimised for each WACC','Cost of capital changes the design and diesel share']];
const C=[];
C.push(new Paragraph({spacing:{after:200},children:[new TextRun({text:'Tables and figures (draft 1, built from Results Register v1 and the frozen NEOS results)',bold:true,font:FONT,size:28})]}));
C.push(cap('Table 1. Study communities, demand and solar resource.'));
C.push(tbl(T.t1,[1.1,1.2,1.9,0.9,0.9,0.8,0.9,0.9,1,1,0.9,0.8]));
C.push(note('Demand from the archetype load profiles; peak is the highest representative-day hour. GHI from NASA POWER daily data, 2001–2020. The cloudy-day factor is the mean irradiance of the dullest 10% of days in a month divided by the monthly mean; the range is across months. Peak per household is the community peak (coincident) divided by households. MTF tier by daily energy per household (Tier 2: ≥0.2 kWh; Tier 3: ≥1.0 kWh; Tier 4: ≥3.4 kWh). Every hybrid design serves all demand, 24 h a day; the Kebbi diesel-only case leaves 0.002% unserved.'));
C.push(pb()); C.push(cap('Table 2. Model inputs, sensitivity ranges and sources.'));
C.push(tbl(T.t2,[2.2,1.1,1.1,1.1,5.5]));
C.push(pb()); C.push(cap('Table 3. Least-cost designs at the base discount rate (12%), hybrid and diesel-only.'));
C.push(tbl(T.t3,[3,1,1,1,1,1,1]));
C.push(note('Up-front cost includes distribution at $160 per connection. PV output used can exceed 100% of demand because energy passed through the battery is counted before battery losses. Largest optimality gap 0.24%.'));
C.push(pb()); C.push(cap('Table 4. Optimal designs and costs under four financing packages.'));
C.push(tbl(T.t4,[1.2,0.8,0.8,0.8,0.9,0.9,1,0.9,1.1,0.9,0.8]));
C.push(note('COM: 30% debt at 16%, 70% equity at 22% (WACC 20.2%). DFI: 70% debt at 10%, 30% equity at 15% (WACC 11.5%). PBG and BLEND add the DARES grant of $600 per connection, paid up front and capped at the up-front cost. The grant is paid after the design is chosen, so it does not change the design: PBG and BLEND were solved as separate runs of the COM and DFI problems, and the small design differences in Rivers and Ogun are within the solver\'s optimality gap. Largest optimality gap 0.86%.'));
C.push(cap('Table 5. Grant per connection needed to reach the Band A tariff ($0.153/kWh) and the NERC mini-grid tariff floor ($0.30/kWh).'));
C.push(tbl(T.t5,[1.2,0.8,1.1,1.5,1.5,1.4,1.4]));
C.push(note('ᵃ Larger than the whole up-front cost of the design, so an up-front capital grant alone cannot reach this tariff; the remainder would have to fund running costs. Grants needed are computed for the design optimised under each package without a grant. Band A: N209.50/kWh at N1,369.48/$ (NERC Supplementary Orders, September 2026).'));
C.push(pb()); C.push(cap('Table 6. Co-optimised (MILP) designs against the fixed-rule benchmark.'));
C.push(tbl(T.t6,[3,1,1,1,1,1,1]));
C.push(note('Benchmark: load-following dispatch with the battery used first and the generator sized to the peak residual load; sizes searched on a 5% grid. Same costs, demand and weather as the MILP; WACC 12%.'));
C.push(pb()); C.push(cap('Table 7. One-at-a-time sensitivity of LCOE, ranked by swing.'));
C.push(tbl(T.t7,[1.6,1.5,1.5,1.5,1.5,0.6,0.6,0.6]));
C.push(note('Each parameter moved to its low and high value with all others at base; the design is optimised separately in every run (57 runs). Rows ordered by the Kebbi ranking. Largest optimality gap 0.85%.'));
C.push(pb()); C.push(cap('Table 8. Comparison with other recent estimates.'));
C.push(tbl(T8,[1.6,1.6,1.5,2,1.6,2.2]));
C.push(note('Values as reported in each source; currencies and years differ. Frankfurt School–UNEP Centre (2015) values are hybrid LCOEs at Basse Santa Su and Hola under private finance; Nair (2026) is an arXiv preprint.'));
C.push(pb());
C.push(img('../figures/Fig1_dispatch.png',500,528)); C.push(cap('Fig. 2. Hourly dispatch of the least-cost hybrid at a WACC of 12% on a normal and a cloudy day in each site\'s dullest month. Bars below zero are battery charging. Hourly values are from the HiGHS dispatch run at the GAMS design (Section 2.8), which gives the same LCOE.'));
C.push(pb()); C.push(img('../figures/Fig2_finance.png',760,338)); C.push(cap('Fig. 3. (a) LCOE net of grant under the four financing packages, with the Band A tariff and the $0.30/kWh tariff floor; (b) diesel share of supply in the commercial and concessional designs.'));
C.push(pb()); C.push(img('../figures/Fig3_grant.png',760,317)); C.push(cap('Fig. 4. Grant per connection needed to reach $0.153/kWh and $0.30/kWh, against the DARES grant ($600) and the up-front cost of each design (black marks).'));
C.push(pb()); C.push(img('../figures/Fig4_tornado.png',760,359)); C.push(cap('Fig. 5. Sensitivity of LCOE to nine parameters at a WACC of 12%, by community. Vertical line: base LCOE.'));
const doc=new Document({styles:{default:{document:{run:{font:FONT,size:22}}}},sections:[{properties:{page:{size:{width:11906,height:16838,orientation:PageOrientation.LANDSCAPE},margin:{top:1440,bottom:1440,left:1440,right:1440}}},children:C}]});
Packer.toBuffer(doc).then(b=>{fs.writeFileSync('../outputs/Tables_Figures.docx',b);console.log('ok')});
