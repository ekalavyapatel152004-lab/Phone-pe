# PhonePe Pulse Analytics (Streamlit)

Multipage, website-style analytics app with state & district geo-maps, 10+ dropdown controls, growth/CAGR/KPIs and top performers.

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Structure
```
app.py                 navigation + global filters
utils/  data.py        loading, cleaning, filters, metrics (cached)
        maps.py        choropleth + animated map builders
        theme.py       CSS, palette, formatting, KPI cards
views/  home, geo_explorer, transactions, users, growth, top_performers, insights
data/   6 PhonePe CSVs + india_states/districts.geojson + district_geo_map.csv
prep_geo.py            district-name → polygon reconciliation (already run)
```
Deploy free on Streamlit Community Cloud: push this folder to GitHub → share.streamlit.io → select `app.py`.
