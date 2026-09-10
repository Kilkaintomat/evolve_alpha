"""Python write guard for the isolated robust run; follows symlinks before permitting writes."""
import os,sys
from pathlib import Path
if os.environ.get("ALPHA_ROBUST_PROTOCOL")=="1":
 _root=Path(__file__).resolve().parents[1]
 def _allowed(path,follow=True):
  if isinstance(path,int) or path is None:return
  raw=os.fsdecode(path)
  if raw==os.devnull:return
  resolved=Path(raw).resolve() if follow else Path(raw).parent.resolve()/Path(raw).name
  if not resolved.is_relative_to(_root):
   raise PermissionError("Robust run cannot write outside its isolated repository: "+str(resolved))
 def _audit(event,args):
  if event=="open":
   path,mode,flags=args
   if (isinstance(mode,str) and any(x in mode for x in "wax+")) or (isinstance(flags,int) and flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)):
    _allowed(path)
  elif event in ("os.remove","os.rmdir"):
   _allowed(args[0],follow=False)
  elif event in ("os.mkdir","os.chmod","os.chown","os.truncate","os.utime"):
   _allowed(args[0])
  elif event=="os.rename":
   _allowed(args[0],follow=False);_allowed(args[1],follow=False)
  elif event=="os.link":
   _allowed(args[0]);_allowed(args[1],follow=False)
  elif event=="os.symlink":
   _allowed(args[1],follow=False)
 sys.addaudithook(_audit)
