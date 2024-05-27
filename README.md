#### WSTĘP

Na seminariuch chcieliśmy pokazać wstępną wersję aplikacji, która ma na celu
pokazanie skutków termalnych i terraformicznych spadku asteroidy. Napoktaliśmy
następujące trudności:

<ol>
 <li>
  Czasami aplikacja nie ma dostępu do api map, przez co nie działa wyszukiwanie
  oraz nie ładuje się błędna lokalizacja (Berlin). Jedynym rozwiązaniem jest
  próba ponownego uruchomienia, aż aplikacja załaduje się na Wrocławiu.
 </li>
 <li>
  Nie dla wszystkich parametrów obliczenia zdają się działać, przykładem takich,
  które powinny działać to:
     średnia: 2100
     gęstość: 1000
     prędkość: 16
     kąt: 20
 </li>
 <li>
 Rozmiary na mapie nie są jeszcze przeskalowane.
 </li>
</ol>

#### PRZYGOTOWANIE I UŻYCIE APLIKACJI

po przeniesiu plików `requirements.txt` oraz `meteor.py`, przed pierwszym
użyciem aplikacji należy wywołać komendy

`python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt`

następnie do włączenia aplikacji wystarczy 

`python meteor.py`


