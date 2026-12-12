
"""Verify reviewed candidate pins and explicit static import in a disposable database."""
from urllib.parse import quote
from forge_audit_catalog import catalog,register
from forge_discover import fetch,require_public
from forge_upstream import decode_file,Upstream
from forge_registry import Registry
from forge_service import ForgeService
from forge_assembly import assemble

def main():
    records=catalog()
    first=records[0]
    require_public(first["repository"])
    prefix="/repos/"+first["repository"]
    license_data=fetch(prefix+"/license?ref="+first["sha"])
    assert license_data["sha"]==first["license_blob"]
    assert license_data["license"]["spdx_id"]=="CC0-1.0"
    decode_file(license_data,65536)
    for row in records:
        data=fetch(prefix+"/contents/"+quote(row["path"],safe="/")+"?ref="+row["sha"])
        assert data["sha"]==row["blob"] and data["path"]==row["path"]
        decode_file(data,32768)
    r=Registry(":memory:")
    try:
        s=ForgeService(r)
        s.auth.create_account("fixture","long-password-1","admin")
        t=s.auth.login("fixture","long-password-1")
        result=register(s,t,"semantic-document")
        assert result["status"]=="quarantined"
        rid,sha=result["resource_id"],result["sha"]
        s.review(t,rid,sha,"commercial-reuse","Pinned CC0 license and full file inspected","Static headings and paragraphs only","Disposable live candidate acceptance",True)
        fragment=Upstream(s).import_fragment(t,rid,sha,result["path"],"Reviewed source blob "+result["source_blob"])
        files=assemble(s,t,dict(name="Fixture",industry="professional",description="",items=["Service"],fragment_ids=[fragment["id"]]))
        assert "My subheading" in files["index.html"]
        assert "licenses/"+str(fragment["id"])+".txt" in files
        print(len(records),"audited source blobs and CC0 license verified; one explicitly reviewed candidate imported in disposable fixture")
    finally:
        r.close()
if __name__=="__main__":
    main()
