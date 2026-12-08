text = "ABCDEFGHIJKL"
options = [(5, 2), (5, 0), (7, 2)]

for chunk_size, chunk_overlap in options:
    print(f"chunk_size={chunk_size}, chunk_overlap={chunk_overlap}")
    for start in range(0, len(text), chunk_size - chunk_overlap):
        end = min(start + chunk_size, len(text))
        print(f"{start}:{end} {text[start:end]}")
        if end == len(text):
            break
