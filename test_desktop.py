from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import uuid
import desktop
import hub
import identity
import install


class Desktop(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base/"Store"
        self.dest = self.base/"المتجر الجديد"
        self.file = self.base/"projects.json"
        subprocess.run(["git","init","-q",self.root],check=True)
        local = patch.object(hub,"STATE",self.base/"state")
        local.start()
        self.addCleanup(local.stop)

    def act(self,name,root=None,to=None,apply=True):
        return desktop.capture(self.file,name,root,to,apply)

    def test_preview_and_register(self):
        self.act("add",to=self.root,apply=False)
        self.assertFalse(self.file.exists())
        self.assertIsNone(identity.read_id(self.root))
        self.act("add",to=self.root)
        first = identity.read_id(self.root)
        self.assertEqual(uuid.UUID(first).version,4)
        self.act("ids")
        self.assertEqual(identity.read_id(self.root),first)
        self.assertEqual(install.git(self.root,"status","--porcelain"),"")

    def test_legacy_onboarding(self):
        hub.save(self.file,dict(projects=[str(self.root)]))
        install.sync(self.root,"init",True)
        self.act("ids")
        self.assertEqual(list(desktop.rows(self.file))[0][2],"متصل")
        self.act("rollback",self.root)
        self.assertFalse((self.root/install.LOCK).exists())
        self.assertIsNotNone(identity.read_id(self.root))

    def test_round_trip(self):
        self.act("scan",to=self.base)
        uid = identity.read_id(self.root)
        self.act("init",self.root)
        self.act("update",self.root)
        hub.save(hub.folder(self.root)/"activity.json",{"tasks":{"A":"done"},"sessions":{}})
        self.root.rename(self.dest)
        self.assertEqual(list(desktop.rows(self.file))[0][2],"المسار مفقود")
        self.act("move",self.root,self.dest,False)
        self.assertEqual(hub.registry(self.file),[self.root])
        self.act("move",self.root,self.dest)
        self.assertEqual(identity.known(install.read(self.file),self.dest),uid)
        self.assertIn("done",self.act("memory",self.dest))
        self.dest.rename(self.root)
        self.act("move",self.dest,self.root)
        self.assertEqual(identity.known(install.read(self.file),self.root),uid)
        self.assertIn("done",self.act("memory",self.root))
        self.act("rollback",self.root)
        self.assertFalse((self.root/install.LOCK).exists())

    def test_duplicate(self):
        self.act("add",to=self.root)
        subprocess.run(["git","init","-q",self.dest],check=True)
        identity.marker(self.dest).write_text(identity.read_id(self.root))
        with self.assertRaises(ValueError):
            self.act("add",to=self.dest)
        self.assertEqual(hub.registry(self.file),[self.root])

    def test_wrong_destination(self):
        self.act("add",to=self.root)
        self.root.rename(self.base/"temp")
        subprocess.run(["git","init","-q",self.dest],check=True)
        with self.assertRaises(ValueError):
            self.act("move",self.root,self.dest)
        self.assertEqual(hub.registry(self.file),[self.root])

    def test_replaced(self):
        self.act("add",to=self.root)
        identity.marker(self.root).write_text(str(uuid.uuid4()))
        with self.assertRaises(ValueError):
            self.act("init",self.root)
        self.assertFalse((self.root/install.LOCK).exists())
