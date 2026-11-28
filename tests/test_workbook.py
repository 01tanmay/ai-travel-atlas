import tempfile,unittest
from pathlib import Path
from openpyxl import Workbook,load_workbook
from backend import main
from backend.workbook import upgrade
from backend.workbook_sync import sync
class WorkbookTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.old=main.DB;main.DB=self.root/'test.db'
  w=Workbook();s=w.active;s.title='Travel History';s.append(['Year','When','Country','Region / State','Place','Status','With whom','Cost (INR)','Notes','Source']);s.append([2025,'1 January','India','Goa','Example','Check',None,None,None,None])
  g=w.create_sheet('Travel Goals');g.append(['Collection','Goal / Place','City','Country','Region','Status','Date / importance','Notes'])
  self.src=self.root/'a.xlsx';self.out=self.root/'b.xlsx';w.save(self.src);upgrade(self.src,self.out)
 def tearDown(self):
  main.DB=self.old;self.tmp.cleanup()
 def edit(self,label,value):
  w=load_workbook(self.out);s=w['Travel History'];h={c.value:c.column for c in s[1]};s.cell(2,h[label]).value=value;w.save(self.out)
 def test_update(self):
  self.assertEqual(sync(self.out)['inserted'],1);i=main.records('visits')[0]['id'];self.edit('Status','Visited')
  self.assertEqual(sync(self.out)['updated'],1);self.assertEqual(main.records('visits')[0]['id'],i);self.assertEqual(main.records('visits')[0]['status'],'Visited');self.assertEqual(sync(self.out)['unchanged'],1)
 def test_conflict(self):
  sync(self.out);r=main.records('visits')[0];main.put('visits',r['id'],main.Record(data={**r,'status':'Rejected'}));self.edit('Status','Visited')
  self.assertEqual(len(sync(self.out)['conflicts']),1);self.assertEqual(main.records('visits')[0]['status'],'Rejected')
 def test_upgrade_preserves(self):
  w=load_workbook(self.out);self.assertEqual(w['Travel History']['E2'].value,'Example');self.assertIn('Journeys',w.sheetnames);self.assertIn('Reference Data',w.sheetnames);self.assertIn('Live Summary',w.sheetnames)
