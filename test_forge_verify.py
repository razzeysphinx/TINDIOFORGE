import io,json,stat,unittest,zipfile,warnings
from forge_generate import export,generate
from forge_framework import adapt
from forge_verify import verify

def archive(files):
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        for name,content in files.items():
            z.writestr(name,content)
    out.seek(0)
    return out

class VerifyTests(unittest.TestCase):
    def test_static_and_framework_source_integrity(self):
        self.assertGreater(verify(io.BytesIO(export(name="Shop",industry="retail",description="",items=["Item"])))["verified_files"],10)
        files=generate("Shop","retail","",["Item"])
        for target in ("react","vue","next","tailwind","react-client","vue-client"):
            adapted=adapt(files,target)
            self.assertEqual(verify(archive(adapted))["verified_files"],len(adapted)-1)
    def test_detect_tampering_extra_and_missing_entries(self):
        files=generate("Shop","retail","",["Item"])
        for changed in (dict(files,**{"index.html":files["index.html"].replace("Shop","Stop")}),dict(files,**{"extra.py":"pass"}),{k:v for k,v in files.items() if k!="style.css"},dict(files,**{"../escape":"x"}),dict(files,**{"INDEX.HTML":"x"}),dict(files,**{"aux.txt":"x"}),dict(files,**{"index.html.":"x"}),dict(files,**{"index.html/child":"x"})):
            with self.assertRaises(ValueError):
                verify(archive(changed))
    def test_duplicate_and_symlink_rejected(self):
        files=generate("Shop","retail","",["Item"])
        for symlink in (False,True):
            data=archive(files)
            with zipfile.ZipFile(data,"a") as z:
                if symlink:
                    info=zipfile.ZipInfo("link")
                    info.create_system=3
                    info.external_attr=(stat.S_IFLNK|0o777)<<16
                    z.writestr(info,"../../private")
                else:
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore",UserWarning)
                        z.writestr("index.html","duplicate")
            data.seek(0)
            with self.assertRaises(ValueError):
                verify(data)

    def test_duplicate_manifest_key_rejected(self):
        files=generate("Shop","retail","",["Item"])
        files["DEPENDENCIES.json"]=files["DEPENDENCIES.json"].replace('{','{"format_version":1,',1)
        with self.assertRaises(ValueError):
            verify(archive(files))

    def test_strict_manifest_version_and_compression(self):
        files=generate("Shop","retail","",["Item"])
        manifest=json.loads(files["DEPENDENCIES.json"])
        for invalid in (True,1.0,"1"):
            manifest["format_version"]=invalid
            changed=dict(files,**{"DEPENDENCIES.json":json.dumps(manifest)})
            with self.assertRaises(ValueError):
                verify(archive(changed))
        out=io.BytesIO()
        with zipfile.ZipFile(out,"w",zipfile.ZIP_BZIP2) as z:
            for name,content in files.items():
                z.writestr(name,content)
        out.seek(0)
        with self.assertRaisesRegex(ValueError,"compression"):
            verify(out)
