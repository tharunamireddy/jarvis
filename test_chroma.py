import chromadb

client = chromadb.PersistentClient(path="./memory")

print("ChromaDB Ready")