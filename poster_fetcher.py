import os
import requests
from bs4 import BeautifulSoup

POSTER_FOLDER="poster"

os.makedirs(POSTER_FOLDER,exist_ok=True)

DEFAULT_POSTER="default.jpg"

def get_poster(imdb_id):
    if not imdb_id:
        return DEFAULT_POSTER
    
    filename=f"{imdb_id}.jpg"
    
    filepath=os.path.join(POSTER_FOLDER,filename)
    #use cached image if it already exsist
    if os.path.exists(filepath):
        return filepath
    imdb_url=f"https://www.imdb.com/title/tt{imdb_id}/"
    
    try:
        headers = {
            "User-Agent":
            "Mozilla/5.0"
        }


        response = requests.get(
            imdb_url,
            headers=headers,
            timeout=5
        )


        response.raise_for_status()


        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )


        image = soup.find(
            "meta",
            property="og:image"
        )


        if not image:
            return DEFAULT_POSTER


        poster_url = image["content"]


        img = requests.get(
            poster_url,
            timeout=5
        )


        with open(filepath, "wb") as f:
            f.write(img.content)


        return filepath


    except Exception:
        return DEFAULT_POSTER