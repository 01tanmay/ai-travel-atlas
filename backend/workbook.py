"""Non-destructive workbook upgrade. Keep original columns and historical text."""
import uuid,re
from datetime import date,datetime
from openpyxl import load_workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter
from backend.journeys import visit_dates
from backend.validation import STATUSES
from backend.import_excel import stable
SCHEMA={
 'Travel History':('visits','Visit ID',{'Year':'year','When':'when','Country':'country','Region / State':'region','Place':'name','Status':'status','With whom':'companions','Cost (INR)':'cost','Notes':'notes','Source':'source','Journey ID':'journey_id','Place type':'place_type','City / District':'city','Start date':'start','End date':'end','Date precision':'date_precision'}),
 'Travel Goals':('goals','Goal ID',{'Collection':'collection','Goal / Place':'name','City':'city','Country':'country','Region':'region','Status':'status','Date / importance':'when','Notes':'notes','Completion date':'completion_date','Linked Visit ID':'linked_visit_id','Priority':'priority'}),
 'Journeys':('trips','Journey ID',{'Journey':'name','Country':'country','Start date':'start','End date':'end','Status':'status','With whom':'companions','Cost (INR)':'cost','Itinerary':'itinerary','Notes':'notes','Category':'category'})
}
LEGACY={'visits':['year','when','country','region','name','status','companions','cost','notes','source'],'goals':['collection','name','city','country','region','status','when','notes']}
def headers(ws):
 return {str(c.value).strip():c.column for c in ws[1] if c.value is not None}
def ensure(ws,name):
 h=headers(ws)
 if name not in h:ws.cell(1,ws.max_column+1 if h else 1,name)
 return headers(ws)[name]
def upgrade(source,destination):
 w=load_workbook(source)
 try:
  for tab,(kind,id_header,fields) in SCHEMA.items():
   ws=w[tab] if tab in w.sheetnames else w.create_sheet(tab)
   h=headers(ws)
   if kind!='trips' and not set(list(fields)[:len(LEGACY[kind])]).issubset(h):raise ValueError('Unexpected original headers in '+tab)
   legacy_col=ensure(ws,'Legacy ID')
   for label in fields:ensure(ws,label)
   ident=ensure(ws,id_header);h=headers(ws);seen=set()
   for r in range(2,ws.max_row+1):
    def cell(label):return ws.cell(r,h[label])
    name_header=next(k for k,v in fields.items() if v=='name')
    if not cell(name_header).value:continue
    if not ws.cell(r,legacy_col).value and kind in LEGACY:
     original={v:cell(k).value for k,v in fields.items() if v in LEGACY[kind]}
     ws.cell(r,legacy_col,stable(kind,original))
    if not ws.cell(r,ident).value:ws.cell(r,ident,kind[:1]+'-'+uuid.uuid4().hex)
    value=str(ws.cell(r,ident).value)
    if value in seen:raise ValueError('Duplicate ID in '+tab)
    seen.add(value)
    if kind=='visits':
     if not cell('Start date').value and not cell('End date').value:
      row={v:cell(k).value for k,v in fields.items()}
      a,b=visit_dates(row)
      if a:cell('Start date').value=a;cell('End date').value=b
     if not cell('Date precision').value:
      cell('Date precision').value='Exact' if cell('Start date').value else 'Year' if cell('Year').value and not cell('When').value else 'Unresolved' if cell('When').value else 'Unknown'
   for label in ('Start date','End date','Completion date'):
    if label in h:
     col=get_column_letter(h[label])
     for r in range(2,max(ws.max_row,1000)+1):ws.cell(r,h[label]).number_format='yyyy-mm-dd'
     dv=DataValidation(type='date',operator='between',formula1='DATE(1900,1,1)',formula2='DATE(2100,12,31)',allow_blank=True);dv.showErrorMessage=True;ws.add_data_validation(dv);dv.add(col+'2:'+col+'10000')
   options={'Status':sorted(STATUSES[kind]),'Date precision':['Exact','Month','Year','Unknown','Unresolved'],'Priority':['Low','Medium','High'],'Place type':['City','Town','Village','Temple','Fort','Trek','Park','Attraction','Region','Other']}
   for label,choices in options.items():
    if label not in h:continue
    col=get_column_letter(h[label]);dv=DataValidation(type='list',formula1='"'+','.join(choices)+'"',allow_blank=True);dv.showErrorMessage=True;ws.add_data_validation(dv);dv.add(col+'2:'+col+'10000')
   ws.freeze_panes='A2';ws.auto_filter.ref='A1:'+get_column_letter(ws.max_column)+str(max(2,ws.max_row))
   for c in ws[1]:
    c.font=Font(color='FFFFFF',bold=True);c.fill=PatternFill('solid',fgColor='176B5D');c.alignment=Alignment(wrap_text=True)
    if ws.column_dimensions[c.column_letter].width<14:ws.column_dimensions[c.column_letter].width=18
   ws.column_dimensions[get_column_letter(legacy_col)].hidden=True
   # Keep IDs visible so users can copy journey references. IDs are fixed values.
  ref=w['Reference Data'] if 'Reference Data' in w.sheetnames else w.create_sheet('Reference Data')
  if not ref['A1'].value:
   for row in [('Field','Allowed values / instructions'),('Visit status',', '.join(sorted(STATUSES['visits']))),('Goal status',', '.join(sorted(STATUSES['goals']))),('Journey status',', '.join(sorted(STATUSES['trips']))),('IDs','Never edit existing IDs. For a new row use a unique ID, e.g. v-2027-001.'),('Dates','Keep historical When text. Use exact dates only if known.'),('Sync','One-way workbook to local app. Missing rows are not deleted.')]:ref.append(row)
   ref.column_dimensions['A'].width=25;ref.column_dimensions['B'].width=90
  # Preserve original dashboard, including existing formulas and formatting.
  dash=w['Live Summary'] if 'Live Summary' in w.sheetnames else w.create_sheet('Live Summary',0)
  for row in dash.iter_rows():
   for cell in row:cell.value=None
  dash.append(['TravelAtlas — live workbook summary','Count'])
  for tab,(kind,_,fields) in SCHEMA.items():
   h=headers(w[tab]);col=get_column_letter(h['Status'])
   for status in sorted(STATUSES[kind]):dash.append([tab+' / '+status,'=COUNTIF(\''+tab+'\'!'+col+':'+col+',"'+status+'")'])
  dash.column_dimensions['A'].width=43;dash.column_dimensions['B'].width=15
  for cell in dash[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='176B5D')
  w.save(destination)
 finally:w.close()
