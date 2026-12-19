"""Tests de la salle de contrôle — un par critère de la spécification."""
import asyncio
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from controlroom.model import Agent, Step, Task  # noqa: E402
from controlroom.store import Store  # noqa: E402
from controlroom.supervisor import ApprovalError, Supervisor, ToolUnavailable  # noqa: E402

AGENT = Agent(id="archive-agent", name="Agent Archives",
              role="Organisation documentaire",
              authorized_ops=["lire", "classifier"],
              approval_ops=["publier"], budget_ceiling_eur="50.00")


def make_task(tid, steps):
    return Task(id=tid, agent_id="archive-agent", title=f"Tâche {tid}",
                steps=steps)


class Base(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.store = Store(self.path)
        self.store.save_agent(AGENT)
        self.sup = Supervisor(self.store, tools={})

    def tearDown(self):
        self.store.close()
        os.unlink(self.path)

    def events_of(self, type_):
        return [e for e in self.store.events() if e["type"] == type_]


class SyncTest(Base):
    def test_action_autorisee_executee(self):
        task = make_task("t1", [Step("lire", "lecture", "2.00", "lecture")])
        self.store.save_task(task)
        asyncio.run(self.sup.run_task(task))
        self.assertEqual(task.status, "terminee")
        self.assertEqual(len(self.events_of("step_executed")), 1)

    def test_action_non_autorisee_refusee_avant_execution(self):
        task = make_task("t2", [Step("deposer_candidature", "envoi", "0.00", "")])
        self.store.save_task(task)
        asyncio.run(self.sup.run_task(task))
        self.assertEqual(task.status, "echouee")
        self.assertEqual(len(self.events_of("permission_denied")), 1)
        self.assertEqual(len(self.events_of("step_executed")), 0)

    def test_refus_humain_aucune_execution(self):
        async def run():
            task = make_task("t3", [Step("publier", "envoi", "3.00", "pub")])
            self.store.save_task(task)
            runner = asyncio.create_task(self.sup.run_task(task))
            await asyncio.sleep(0.05)
            pending = self.sup.pending_approvals()
            self.assertEqual(len(pending), 1)
            self.sup.refuse(pending[0].id, "Marie Aubert")
            return await runner
        task = asyncio.run(run())
        self.assertEqual(task.status, "echouee")
        self.assertEqual(len(self.events_of("step_executed")), 0)
        self.assertEqual(len(self.events_of("approval_refused")), 1)

    def test_double_approbation_une_seule_execution(self):
        async def run():
            task = make_task("t4", [Step("publier", "envoi", "3.00", "pub")])
            self.store.save_task(task)
            runner = asyncio.create_task(self.sup.run_task(task))
            await asyncio.sleep(0.05)
            ap = self.sup.pending_approvals()[0]
            self.sup.approve(ap.id, "Paul Marchand")
            with self.assertRaises(ApprovalError):
                self.sup.approve(ap.id, "Paul Marchand")
            return await runner
        task = asyncio.run(run())
        self.assertEqual(task.status, "terminee")
        self.assertEqual(len(self.events_of("step_executed")), 1)

    def test_budget_depasse_blocage(self):
        task = make_task("t5", [Step("lire", "lecture", "30.00", "a"),
                                Step("classifier", "classification", "30.00", "b")])
        self.store.save_task(task)
        asyncio.run(self.sup.run_task(task))
        self.assertEqual(task.status, "bloquee")
        self.assertEqual(len(self.events_of("budget_blocked")), 1)
        self.assertEqual(len(self.events_of("step_executed")), 1)

    def test_outil_indisponible_incident(self):
        def down(step):
            raise ToolUnavailable("hors ligne")
        self.sup.tools["ocr"] = down
        task = make_task("t6", [Step("classifier", "ocr", "4.00", "ocr")])
        self.store.save_task(task)
        asyncio.run(self.sup.run_task(task))
        self.assertEqual(task.status, "en_attente_incident")
        self.assertEqual(len(self.events_of("incident")), 1)
        self.assertEqual(len(self.events_of("step_executed")), 0)


class AsyncTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.store = Store(self.path)
        self.store.save_agent(AGENT)
        self.sup = Supervisor(self.store, tools={})

    def tearDown(self):
        self.store.close()
        os.unlink(self.path)

    async def test_validation_necessaire_tache_suspendue(self):
        task = make_task("t7", [Step("publier", "envoi", "3.00", "pub")])
        self.store.save_task(task)
        runner = asyncio.create_task(self.sup.run_task(task))
        await asyncio.sleep(0.05)
        self.assertEqual(task.status, "suspendue")
        self.assertEqual(len(self.sup.pending_approvals()), 1)
        self.sup.approve(self.sup.pending_approvals()[0].id, "Sofia Ricci")
        await runner
        self.assertEqual(task.status, "terminee")

    async def test_pause_globale_aucune_action(self):
        self.sup.pause_all("Nora Petit")
        task = make_task("t8", [Step("lire", "lecture", "2.00", "lecture")])
        self.store.save_task(task)
        runner = asyncio.create_task(self.sup.run_task(task))
        await asyncio.sleep(0.05)
        executed = [e for e in self.store.events()
                    if e["type"] == "step_executed"]
        self.assertEqual(executed, [])
        self.sup.resume_all("Nora Petit")
        await runner
        self.assertEqual(task.status, "terminee")

    async def test_redemarrage_etats_sans_reexecution(self):
        task = make_task("t9", [Step("publier", "envoi", "3.00", "pub")])
        self.store.save_task(task)
        runner = asyncio.create_task(self.sup.run_task(task))
        await asyncio.sleep(0.05)
        self.assertEqual(task.status, "suspendue")
        runner.cancel()
        # Redémarrage : nouvel accès à la même base
        self.store.close()
        store2 = Store(self.path)
        restored = store2.task("t9")
        self.assertEqual(restored.status, "suspendue")
        self.assertEqual(restored.current_step, 0)
        pending = [a for a in store2.approvals() if a.status == "en_attente"]
        self.assertEqual(len(pending), 1)
        executed = [e for e in store2.events() if e["type"] == "step_executed"]
        self.assertEqual(executed, [])
        store2.close()
        self.store = Store(self.path)  # pour le tearDown


if __name__ == "__main__":
    unittest.main()
