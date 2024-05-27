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
   <ol>
    <li>średnia: 2100</li>
    <li>gęstość: 1000</li>
    <li>prędkość: 16</li>
    <li>kąt: 20</li>
   </ol>
 </li>
 <li>
 Rozmiary na mapie nie są jeszcze przeskalowane.
 </li>
</ol>

#### PRZYGOTOWANIE I UŻYCIE APLIKACJI

Po przeniesiu plików `requirements.txt` oraz `meteor.py` do wspólnego folderu, przed pierwszym
użyciem aplikacji należy wywołać komendy

```
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
```

następnie do włączenia aplikacji wystarczy 

`python meteor.py`

#### ZRZUCANIE METEORYTU

W celu zrzucenia meteorytu, należy wypełnić pola parametrów, a następnie
kliknąć prawym przyciskiem myszy na docelowym miejscu na mapie
i wybrać opcję `zrzuć meteoryt`.
