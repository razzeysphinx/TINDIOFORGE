import sqlite3,tempfile,unittest
from pathlib import Path
from forge_registry import Registry
from forge_service import ForgeService
from forge_backup import backup

class BackupTests(unittest.TestCase):
    def test_recover_without_sessions(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/"forge.db"
            dst=Path(tmp)/"copy.db"
            registry=Registry(src)
            try:
                service=ForgeService(registry)
                service.auth.create_account("admin","long-password-1","admin")
                token=service.auth.login("admin","long-password-1")
                service.register(token,"owner/repo","ui","a"*40,"MIT")
                backup(src,dst)
                with self.assertRaises(FileExistsError):
                    backup(src,dst)
                self.assertEqual(service.auth.identity(token)[0],"admin")
                restored=Registry(dst)
                try:
                    copy=ForgeService(restored)
                    with self.assertRaises(PermissionError):
                        copy.auth.identity(token)
                    self.assertEqual(len(copy.search(copy.auth.login("admin","long-password-1"))),1)
                finally:
                    restored.close()
            finally:
                registry.close()

    def test_archive_and_presets_survive_backup(self):
        from forge_projects import Projects
        from forge_components import ComponentPresets
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/"forge.db"
            dst=Path(tmp)/"copy.db"
            registry=Registry(src)
            try:
                service=ForgeService(registry)
                service.auth.create_account("owner","long-password-1")
                token=service.auth.login("owner","long-password-1")
                blocks=ComponentPresets(service)
                block={"component":"feature-grid","title":"Feature","rows":[{"label":"Actual","value":"Detail"}]}
                preset=blocks.save(token,"Reusable",block)
                projects=Projects(service)
                project=projects.save(token,dict(name="Shop",industry="retail",description="",items=["Item"],component_blocks=[block]))
                projects.set_archived(token,project["id"],1,True)
                backup(src,dst)
                restored=Registry(dst)
                try:
                    copy=ForgeService(restored)
                    login=copy.auth.login("owner","long-password-1")
                    self.assertEqual(ComponentPresets(copy).list(login)[0]["id"],preset["id"])
                    p=Projects(copy)
                    self.assertEqual(p.list(login),[])
                    self.assertEqual(p.list(login,archived=True)[0]["revision"],2)
                    p.set_archived(login,project["id"],2,False)
                    self.assertEqual(p.list(login)[0]["brief"]["component_blocks"],[block])
                    self.assertEqual(len(p.history(login,project["id"])),3)
                finally:
                    restored.close()
            finally:
                registry.close()
