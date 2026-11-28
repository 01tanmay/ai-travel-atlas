"""Merge journal with exact rollback when the retained record has not changed."""
import json
def log_merge(c,keep,remove,before,after):
 c.execute('CREATE TABLE IF NOT EXISTS merge_journal (remove_id TEXT PRIMARY KEY,keep_id TEXT NOT NULL,before_payload TEXT NOT NULL,after_payload TEXT NOT NULL)')
 c.execute('INSERT OR REPLACE INTO merge_journal VALUES (?,?,?,?)',(remove,keep,before,after))
def undo(c,i):
 c.execute('CREATE TABLE IF NOT EXISTS merge_archive (id TEXT PRIMARY KEY,payload TEXT NOT NULL)')
 c.execute('CREATE TABLE IF NOT EXISTS merge_journal (remove_id TEXT PRIMARY KEY,keep_id TEXT NOT NULL,before_payload TEXT NOT NULL,after_payload TEXT NOT NULL)')
 hit=c.execute('SELECT payload FROM merge_archive WHERE id=?',(i,)).fetchone()
 if not hit:raise LookupError('Archived candidate missing')
 if c.execute('SELECT 1 FROM records WHERE id=?',(i,)).fetchone():raise ValueError('ID already exists')
 journal=c.execute('SELECT keep_id,before_payload,after_payload FROM merge_journal WHERE remove_id=?',(i,)).fetchone()
 if journal:
  keep,before,after=journal
  current=c.execute("SELECT payload FROM records WHERE id=? AND kind='visits'",(keep,)).fetchone()
  if not current or json.loads(current[0])!=json.loads(after):raise ValueError('Retained record changed. Undo newer merges first; no records were modified.')
  c.execute('UPDATE records SET payload=? WHERE id=?',(before,keep))
 c.execute("INSERT INTO records VALUES (?,'visits',?)",(i,hit[0]))
 c.execute('DELETE FROM merge_archive WHERE id=?',(i,));c.execute('DELETE FROM merge_journal WHERE remove_id=?',(i,))
 return {'ok':True,'full_undo':bool(journal)}
