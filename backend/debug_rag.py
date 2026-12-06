from apps.accounts.models import User
from apps.documents.models import Document
from apps.chat.rag import retrieve, build_messages
from apps.core.llm import complete

user = User.objects.get(email="aaradhya@gmail.com")
print("DOCUMENTS:")
for d in Document.objects.all():
    print(" -", d.title, "|", d.status, "| chunks:", d.chunks.count(), "|", d.error)

question = "how many days of paid leave do employees get?"
chunks = retrieve(user, question)
print("CHUNKS FOUND:", len(chunks))
for c in chunks:
    print(" -", c.document.title, "|", c.content[:90].replace("\n", " "))
if chunks:
    print("ANSWER:", complete(build_messages(question, chunks)))
