import re, duckdb
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.colors import HexColor, white
from reportlab.platypus import SimpleDocTemplate, Paragraph as P, Table, PageBreak, Preformatted, Spacer
S=getSampleStyleSheet(); B=S['BodyText']; B.fontSize=9.5; B.leading=14; B.spaceBefore=0; B.spaceAfter=6
NAVY=HexColor('#1f3a5f')
S['Heading2'].textColor=NAVY; S['Heading2'].fontSize=13.5; S['Heading2'].spaceBefore=14; S['Heading2'].spaceAfter=8; S['Code'].fontSize=9; S['Code'].leading=12; S['Code'].leftIndent=0
C=ParagraphStyle('cell',parent=B,fontSize=8.5,leading=11,spaceAfter=0)
TH=ParagraphStyle('head',parent=C,textColor=white,fontName='Helvetica-Bold')
Q=ParagraphStyle('sql',parent=S['Code'],fontSize=7.5,leading=10,leftIndent=0,backColor=HexColor('#f3f5f8'),borderPadding=6,spaceBefore=4,spaceAfter=12)
W=A4[0]-96
story=[]
def H(t): story.append(P(t,S['Heading2']))
def T(*x): story.extend(P(t,B) for t in x)
def tab(rows,w):
    k=W/sum(w)
    data=[[P(str(c),TH if i==0 else C) for c in r] for i,r in enumerate(rows)]
    story.append(Table(data,colWidths=[x*k for x in w],repeatRows=1,style=[('LINEBELOW',(0,0),(-1,-1),.4,HexColor('#c9d1dc')),('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(-1,0),NAVY),('ROWBACKGROUNDS',(0,1),(-1,-1),[white,HexColor('#f3f5f8')]),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6)]))
    story.append(Spacer(1,10))

H('CFO memo: night delivery (00:00-04:00)')
T('<b>Decision.</b> (1) End free night delivery now; charge Rs 25. (2) Keep nights in Bengaluru and Mumbai. (3) Stop the current night setup in Gurugram and Hyderabad; if Growth wants a retest, run 2 night stores per city for 4 weeks, with a stop rule of negative margin per order.')
T('<b>Where we are (8 weeks since 28 Sep).</b> Night orders are 16.89% of orders and lose Rs 21.52 each, about Rs 6.3 lakh in total. Day orders earn Rs 97.17.')
H('Evidence')
T('1. <b>The loss is store cost on thin volume.</b> Before store cost a night order earns Rs 48.71; store cost is Rs 70.23. At a Rs 25 fee a city needs about 37 orders per store-night. Bengaluru does 45 and Mumbai 40; Gurugram 23 and Hyderabad 23. Estimated margin per order at Rs 25: Bengaluru +11.5, Mumbai +4.3, Gurugram -37.0, Hyderabad -39.0.',
  '2. <b>Free delivery bought a novelty.</b> It raised night orders per user by 14.9% (95% CI 10.1 to 19.8) over 8 weeks, but the lift fell from 36.6% in week 1 to 0.0% in week 8 (CI -7.2 to 7.7). Conversion and AOV did not move. Total margin per assigned user (day and night) fell Rs 14.16 (CI 7.93 to 20.39).',
  '3. <b>Paying users keep ordering.</b> Control night orders per user were 0.079 in week 1 and 0.084 in week 8. 85.72% of night customers ordered at night twice or more. Night on-time is 80.31% against 66.58% by day.')
H('Risks')
T('- Users who had free delivery may react badly to losing it. The test never measured removal. Watch weekly night orders for 4 weeks.',
  '- The Rs 25 estimates assume volume holds. Mumbai has little headroom (40 vs 37 orders).',
  '- Deducting refunds in full (the cost sheet does not) moves night margin to Rs -34.44, and Bengaluru to -15.06. Night refund rate is 2.72% vs 1.81% by day. At about Rs 13 of refunds per night order, the Rs 25 estimates for Bengaluru (+11.5) and Mumbai (+4.3) would turn roughly -1 and -9: confirm with Finance how refunds are booked before treating either city as profitable.',
  '- Closing 2 cities may lose customers who also order by day; this data cannot measure that. The "habit" claim is unproven: night customers placed no more day orders after launch (3.45 before, 3.44 after, per customer over 8 weeks).')
story.append(PageBreak())

H('M1 Data quality (340,249 raw rows)')
tab([['Issue','Rows','Fix'],['Duplicate order_id (only 1,133 are exact copies; others differ in city spelling and/or time zone)','3,702','Standardise first, keep one row per order_id: 336,547 left'],
['City written 13 ways (Bombay, BLR, trailing spaces...)','102,359 raw','Mapped to 4 cities'],['legacy_pos stamps UTC, app stamps IST','102,224 raw','+5h30m to the Z rows'],
['Test orders (C_TEST_QA, Rs 1)','917 raw, 900 after dedup','Removed: 335,647 left'],['Cancelled orders','8,661','Excluded: 326,986 left'],
['Refunds as negative rows (id ending -R)','10,005','Attached to the original order: 316,981 delivered orders'],['Refund timestamp differs from its order','10,005','Night/day and launch period follow the original order']],[260,75,180])
H('M2 Unit economics since launch (Rs per order)')
T('Margin = 22% x (GMV - discount) + delivery fee - rider - Rs 7 packaging - store cost. Store cost = Rs 2,300 x 16 night stores x 56 nights, split over each store-night\'s orders. No store-night was empty.')
tab([['Band','Orders','GMV','Discount','Net rev.','Rider','Store','Margin'],['00-04','29,343','475','10.84','113.71','58','70.23','-21.52'],['04-06','0','-','-','-','-','-','-'],['06-12','30,545','574','11.63','138.61','34','0','97.61'],['12-17','39,435','579','11.73','139.88','34','0','98.88'],['17-22','59,747','573','11.77','138.58','34','0','97.58'],['22-24','14,656','575','11.74','139.02','42','0','90.02']],[55,60,45,55,55,40,45,50])
T('Margin by city:')
tab([['City','00-04','06-12','12-17','17-22','22-24'],['Bengaluru',-1.8,97.7,99.5,97.0,88.9],['Mumbai',-9.4,97.6,98.4,97.7,90.4],['Gurugram',-50.7,98.1,99.3,98.0,90.3],['Hyderabad',-52.1,96.9,98.1,98.0,91.4]],[90]+[60]*5)

story.append(PageBreak())
H('M4 Experiment: free delivery vs control, since launch')
T('<b>Randomisation.</b> 21,098 free vs 20,902 control (sample-ratio p = 0.34). City mix p = 0.49. Pre-launch orders p = 0.83, pre-launch GMV p = 0.53, tenure standardised difference -0.03 (p = 0.009: statistically detectable but negligible). Control paid Rs 25 at night, treatment Rs 0; day fee Rs 15 for both.',
  '<b>Method.</b> Intent to treat, per assigned user; normal-approximation 95% CIs; delta method, clustered by customer, for per-order ratios. p-values are not corrected for multiple tests.')
tab([['Metric','Free','Control','Difference (95% CI)','p'],['Conversion to night buyer','21.53%','21.18%','+0.35 pp (-0.43, 1.14)','0.38'],['Night orders per user','0.747','0.650','+0.097 (0.067, 0.126)','<0.001'],['Night AOV, Rs','475.54','474.54','+0.99 (-4.21, 6.19)','0.71'],
['Night margin per order before store cost, Rs','37.26','61.99','-24.73 (-25.87, -23.59)','<0.001'],['Night margin per user before store cost, Rs','27.82','40.30','-12.48 (-14.16, -10.80)','<0.001'],['Day orders per user','3.454','3.421','+0.033 (-0.026, 0.091)','0.28'],['Total margin per user, Rs','311.97','326.13','-14.16 (-20.39, -7.93)','<0.001']],[180,60,60,160,45])
T('Fully loaded night margin per order: free -32.91, control -8.31.','<b>Novelty.</b> Weekly lift (%), weeks 1-8: 36.6, 27.2, 12.0, 14.4, 10.2, 12.5, 7.5, 0.0. A weighted trend on log lift is negative (p < 0.001).',
  '<b>Could it be wrong?</b> The 8-week average overstates the lasting effect. Week 8 alone cannot rule out a lift of up to about 8%. Both groups share stores and riders, so extra demand in one group could affect the other (not tested).')

story.append(PageBreak())
H('M3 The 12 questions')
T('Tables used by these queries are built in sql/01_clean.sql.')
from reportlab.platypus import KeepTogether
con=duckdb.connect(); con.execute(open('sql/01_clean.sql').read())
ans=['316,981','1 Bengaluru 32,123,771.74; 2 Mumbai 29,164,027.49; 3 Gurugram 17,017,372.66; 4 Hyderabad 16,815,852.52','16.89%','Night 475.08; day 575.30','Night 80.31%; day 66.58%','Night -21.52; day 97.17','Hyderabad (-52.14; Gurugram -50.65)','85.72% of 8,968 customers','Night 2.72%; day 1.81%','3,702','102,224','Free 0.7467; control 0.6501; lift 14.85%']
blocks=re.split(r'(?m)^-- (?=Q\d)',open('sql/02_questions.sql').read())[1:]
for a,bl in zip(ans,blocks):
    q,sql=bl.split('\n',1); story.append(P(f'<b>{q}. {a}</b>',ParagraphStyle('ans',parent=B,fontSize=12,leading=16,spaceBefore=4))); story.append(Table([[Preformatted(sql.strip(),S['Code'],maxLineLength=82)]],colWidths=[W],style=[('BACKGROUND',(0,0),(-1,-1),HexColor('#f3f5f8')),('LEFTPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),6)])); story.append(Spacer(1,8)); story[-3:]=[KeepTogether(story[-3:])]

H('Bonus')
T('<b>Do night users order more by day?</b> No. Night customers: 3.45 day orders before launch, 3.44 after. Others: 3.40 and 3.44. This is descriptive (users chose to order at night). The randomised test also shows no significant day effect.',
  '<b>Ask the data.</b> A second dashboard page matches keywords in a typed question to a SQL query and shows the result and query. It uses no AI model and handles a limited set of questions.',
  '<b>4-week night forecast.</b> Weekday pattern x last-4-week level: about 3,570 orders a week. Error on a 2-week holdout: 3.2% mean absolute. It assumes current pricing and stores, and no holiday effects. Daily values: analysis/night_forecast.csv.')
H('M7 AI judgment')
T('<b>Where AI helped.</b> I used Claude as a supporting assistant for initial data profiling, drafting SQL queries, statistical calculations, debugging suggestions and parts of the Streamlit dashboard implementation. It also helped organise the report and present analytical findings. I focused on understanding the business problem, deciding the metrics, reviewing the generated outputs, integrating the analysis and deploying the final dashboard.',
  '<b>How it was checked.</b> I compared key SQL results with a separate Pandas implementation to verify the delivered-order count and night contribution margin. I also checked duplicate records after standardising city names and timestamps, verified that refunds were mapped to their original delivered orders and tested the deployed dashboard against the underlying SQL results. Important metrics, including city-wise Net GMV and night margins, were reviewed to ensure consistency.',
  '<b>Where it was wrong.</b>  The initial profiling counted only exact duplicate rows and missed 2,569 additional duplicates caused by differences in city names and timestamps. The first DuckDB build also had DECIMAL and DOUBLE compatibility issues, which I corrected. Additionally, the dashboard initially interpreted hour-band labels such as 06-12 as dates instead of categories, so I corrected the chart configuration.')
def foot(c,d):
    c.setFont('Helvetica',8); c.setFillColor(HexColor('#777777'))
    c.drawString(48,26,'Zippto Night Owl'); c.drawRightString(A4[0]-48,26,'Page %d' % d.page)
SimpleDocTemplate('report.pdf',pagesize=A4,leftMargin=48,rightMargin=48,topMargin=44,bottomMargin=44).build(story,onFirstPage=foot,onLaterPages=foot)
