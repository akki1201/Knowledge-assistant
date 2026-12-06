import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import Role, User
from apps.core.llm import complete

from ...rag import build_messages, retrieve

JUDGE_PROMPT = """You are grading a RAG system. Reply with JSON only: {"faithful": 0 or 1, "correct": 0 or 1}.
faithful = 1 if every claim in the ANSWER is supported by the CONTEXT.
correct = 1 if the ANSWER conveys the same facts as the EXPECTED answer."""


class Command(BaseCommand):
    help = "Score retrieval hit-rate, faithfulness and correctness on a JSON eval set."

    def add_arguments(self, parser):
        parser.add_argument("--org", required=True, help="Organization id to evaluate against")
        parser.add_argument("--file", required=True, help='JSON list of {"question", "expected", "source"?}')

    def handle(self, *args, org, file, **options):
        admin = User.objects.filter(organization_id=org, role=Role.ADMIN).first()
        if admin is None:
            raise CommandError("No admin user found for that organization.")
        cases = json.loads(Path(file).read_text())
        totals = {"hit": 0, "faithful": 0, "correct": 0}
        hit_cases = 0

        for case in cases:
            chunks = retrieve(admin, case["question"])
            answer = complete(build_messages(case["question"], chunks))
            if "source" in case:
                hit_cases += 1
                totals["hit"] += any(case["source"].lower() in chunk.document.title.lower() for chunk in chunks)
            context = "\n".join(chunk.content for chunk in chunks)
            verdict = json.loads(
                complete(
                    [
                        {"role": "system", "content": JUDGE_PROMPT},
                        {
                            "role": "user",
                            "content": f"CONTEXT:\n{context}\n\nEXPECTED:\n{case['expected']}\n\nANSWER:\n{answer}",
                        },
                    ]
                )
            )
            totals["faithful"] += int(verdict["faithful"])
            totals["correct"] += int(verdict["correct"])

        count = len(cases)
        self.stdout.write(f"Cases: {count}")
        if hit_cases:
            self.stdout.write(f"Retrieval hit rate: {totals['hit'] / hit_cases:.0%}")
        self.stdout.write(f"Faithfulness: {totals['faithful'] / count:.0%}")
        self.stdout.write(f"Correctness: {totals['correct'] / count:.0%}")
