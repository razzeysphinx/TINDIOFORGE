"""Opt-in live public GitHub metadata acceptance check."""
from forge_registry import Registry
from forge_service import ForgeService
from forge_discover import discover

def main():
    registry=Registry(":memory:")
    try:
        service=ForgeService(registry)
        service.auth.create_account("admin","long-password-1","admin")
        token=service.auth.login("admin","long-password-1")
        first=discover(service,token,"octocat/Hello-World","example")
        assert first["status"]=="quarantined"
        assert len(first["sha"])==40
        second=discover(service,token,"octocat/Hello-World","example")
        assert first["id"]==second["id"]
        if first["sha"]==second["sha"]:
            assert not second["new_version"]
        print("Live public metadata discovery passed")
    finally:
        registry.close()

if __name__=="__main__":
    main()
