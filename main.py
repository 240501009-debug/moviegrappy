from neo4j import GraphDatabase
import json
import os

# -------------------------------
# NEO4J BAĞLANTI AYARLARI
# -------------------------------
URI = "bolt://localhost:7687"
USER = "neo4j"
PASSWORD = "proje3kod"  # kendi şifreni yaz

driver = None
selected_movie = None
search_results = []


def connect_db():
    global driver
    try:
        driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
        with driver.session() as session:
            session.run("RETURN 1")
        print("Neo4j bağlantısı başarılı.")
        return True
    except:
        print("Neo4j veritabanına bağlanılamadı!")
        return False


# -------------------------------
# FİLM ARAMA
# -------------------------------
def search_movie():
    global search_results
    keyword = input("Aranacak film adı: ").strip()

    if keyword == "":
        print("Boş arama yapılamaz!")
        return

    query = """
    MATCH (m:Movie)
    WHERE m.title CONTAINS $key
    RETURN m.title AS title, m.released AS year
    """

    with driver.session() as session:
        result = session.run(query, key=keyword)
        search_results = result.data()

    if len(search_results) == 0:
        print("Film bulunamadı.")
        return

    for i, movie in enumerate(search_results):
        print(f"{i+1}) {movie['title']} ({movie['year']})")


# -------------------------------
# FİLM DETAY GÖSTERME
# -------------------------------
def show_movie_detail():
    global selected_movie

    if len(search_results) == 0:
        print("Önce film araması yapmalısınız.")
        return

    try:
        choice = int(input("Film numarası seçin: "))
        selected_movie = search_results[choice - 1]
    except:
        print("Geçersiz seçim!")
        return

    query = """
    MATCH (m:Movie {title:$title})
    OPTIONAL MATCH (m)<-[:DIRECTED]-(d:Person)
    OPTIONAL MATCH (m)<-[:ACTED_IN]-(a:Person)
    RETURN m.title AS title, m.released AS year, m.tagline AS tagline,
           collect(DISTINCT d.name) AS directors,
           collect(DISTINCT a.name)[0..5] AS actors
    """

    with driver.session() as session:
        result = session.run(query, title=selected_movie["title"]).single()

    print("\nFilm Adı:", result["title"])
    print("Yıl:", result["year"])
    print("Tagline:", result["tagline"] if result["tagline"] else "Yok")

    print("\nYönetmenler:")
    for d in result["directors"]:
        print("-", d)

    print("\nOyuncular:")
    for a in result["actors"]:
        print("-", a)


# -------------------------------
# GRAPH.JSON OLUŞTURMA
# -------------------------------
def create_graph_json():
    if selected_movie is None:
        print("Önce film seçmelisiniz.")
        return

    query = """
    MATCH (m:Movie {title:$title})
    OPTIONAL MATCH (m)<-[r]-(p:Person)
    RETURN m, p, type(r) AS rel
    """

    nodes = []
    links = []
    node_ids = {}

    with driver.session() as session:
        results = session.run(query, title=selected_movie["title"])

        for record in results:
            movie = record["m"]
            person = record["p"]
            rel = record["rel"]

            if movie.id not in node_ids:
                node_ids[movie.id] = len(nodes)
                nodes.append({
                    "id": movie.id,
                    "label": "Movie",
                    "title": movie["title"]
                })

            if person:
                if person.id not in node_ids:
                    node_ids[person.id] = len(nodes)
                    nodes.append({
                        "id": person.id,
                        "label": "Person",
                        "name": person["name"]
                    })

                links.append({
                    "source": movie.id,
                    "target": person.id,
                    "type": rel
                })

    os.makedirs("exports", exist_ok=True)

    graph = {
        "nodes": nodes,
        "links": links
    }

    with open("exports/graph.json", "w", encoding="utf-8") as f:
        json.dump(graph, f, indent=4, ensure_ascii=False)

    print("graph.json oluşturuldu: exports/graph.json")


# -------------------------------
# ANA MENÜ
# -------------------------------
def menu():
    while True:
        print("\n--- MovieGraphPy ---")
        print("1) Film Ara")
        print("2) Film Detayı Göster")
        print("3) Seçili Film için graph.json Oluştur")
        print("4) Çıkış")

        choice = input("Seçiminiz: ")

        if choice == "1":
            search_movie()
        elif choice == "2":
            show_movie_detail()
        elif choice == "3":
            create_graph_json()
        elif choice == "4":
            print("Çıkış yapılıyor...")
            break
        else:
            print("Geçersiz seçim!")


# -------------------------------
# PROGRAM BAŞLANGICI
# -------------------------------
if connect_db():
    menu()
