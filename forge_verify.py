"""Read-only structural and checksum verification of a Forge ZIP; never extract or execute files.

Integrity is relative to the included manifest, not cryptographic publisher authentication.
"""
import argparse
import hashlib
import json
import re
import stat
import zipfile

MANIFEST="DEPENDENCIES.json"
MAX_FILES=256
MAX_FILE=16*1024*1024
MAX_TOTAL=64*1024*1024
RESERVED_WINDOWS={"CON","PRN","AUX","NUL",*("COM"+str(n) for n in range(1,10)),*("LPT"+str(n) for n in range(1,10))}

def safe_path(name):
    return isinstance(name,str) and 1<=len(name)<=240 and all(
        part not in (".","..") and not part.endswith(".") and part.split(".",1)[0].upper() not in RESERVED_WINDOWS and re.fullmatch(r"[A-Za-z0-9_.-]+",part)
        for part in name.split("/")
    )

def unique_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key')
        result[key]=value
    return result

def verify(source):
    with zipfile.ZipFile(source) as archive:
        entries=archive.infolist()
        if not 1<=len(entries)<=MAX_FILES:
            raise ValueError("Archive entry count outside limits")
        seen=set()
        total=0
        for item in entries:
            mode=(item.external_attr>>16)&0xffff
            kind=stat.S_IFMT(mode)
            if not safe_path(item.filename) or item.filename!=item.orig_filename or item.filename.lower() in seen:
                raise ValueError("Unsafe or duplicate archive path")
            seen.add(item.filename.lower())
            if item.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED):
                raise ValueError("Unsupported archive compression")
            if item.is_dir() or kind not in (0,stat.S_IFREG) or item.flag_bits&1:
                raise ValueError("Only ordinary unencrypted files are supported")
            if not 0<=item.file_size<=MAX_FILE:
                raise ValueError("Archive file exceeds limit")
            total+=item.file_size
            if total>MAX_TOTAL:
                raise ValueError("Archive total exceeds limit")
        for name in seen:
            parts=name.split('/')
            if any('/'.join(parts[:i]) in seen for i in range(1,len(parts))):
                raise ValueError('File and directory paths collide')
        names=set(archive.namelist())
        if not {MANIFEST,"index.html","server.py","style.css","project.json","THIRD_PARTY.json"}<=names:
            raise ValueError("Required Forge export files missing")
        if archive.getinfo(MANIFEST).file_size>1024*1024:
            raise ValueError("Manifest exceeds limit")
        manifest=json.loads(archive.read(MANIFEST).decode("utf-8"),object_pairs_hook=unique_object)
        if not isinstance(manifest,dict) or type(manifest.get("format_version")) is not int or manifest.get("format_version")!=1 or not isinstance(manifest.get("files"),list):
            raise ValueError("Unsupported export manifest")
        expected={}
        for row in manifest["files"]:
            if not isinstance(row,dict) or set(row)!={"path","sha256","bytes"}:
                raise ValueError("Invalid manifest entry")
            name,digest,size=row["path"],row["sha256"],row["bytes"]
            if not safe_path(name) or name==MANIFEST or name in expected or not isinstance(digest,str) or not re.fullmatch(r"[a-f0-9]{64}",digest) or type(size) is not int or not 0<=size<=MAX_FILE:
                raise ValueError("Invalid manifest file identity")
            expected[name]=(digest,size)
        if names-{MANIFEST}!=set(expected):
            raise ValueError("Manifest file list mismatch")
        for name,(digest,size) in expected.items():
            info=archive.getinfo(name)
            if info.file_size!=size:
                raise ValueError("File size mismatch: "+name)
            h=hashlib.sha256()
            count=0
            with archive.open(info) as file:
                while True:
                    chunk=file.read(65536)
                    if not chunk:
                        break
                    count+=len(chunk)
                    if count>size:
                        raise ValueError("File exceeds declared size: "+name)
                    h.update(chunk)
            if count!=size or h.hexdigest()!=digest:
                raise ValueError("File checksum mismatch: "+name)
        return {"verified_files":len(expected),"verified_bytes":sum(size for _,size in expected.values()),"target":manifest.get("target"),"scope":"Included manifest consistency only; not publisher authenticity, malware scanning or functional testing."}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip")
    args=parser.parse_args()
    try:
        result=verify(args.zip)
    except (OSError,ValueError,TypeError,KeyError,RuntimeError,zipfile.BadZipFile,NotImplementedError) as exc:
        parser.exit(1,"Verification failed: "+str(exc)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":
    main()
