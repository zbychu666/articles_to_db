let chart;

async function fetchAssets() {
  const res = await fetch('/get_all_assets'); // załóżmy że ten endpoint istnieje
  const data = await res.json();
  const select = document.getElementById('asset-select');
  data.forEach(asset => {
    const option = document.createElement('option');
    option.value = asset.id;
    option.textContent = asset.name;
    select.appendChild(option);
  });

  select.addEventListener('change', () => {
    fetchAndRenderChart(select.value);
  });

  // automatyczny start z pierwszym assetem
  if (data.length > 0) {
    select.value = data[0].id;
    fetchAndRenderChart(data[0].id);
  }
}

async function fetchAndRenderChart(assetId) {
  const res = await fetch(`/asset_data/${assetId}`);
  const { data } = await res.json();

  const seenDates = new Set();
  const labels = [];
  const priceData = [];
  const articleDots = [];
  const optionMarkers = [];
  const commercialsData = [];
  const nonCommercialsData = [];

  const tooltipMap = {};

  for (let i = 0; i < data.length; i++) {
    const row = data[i];
    const date = row.price_date;
    if (seenDates.has(date)) continue;
    seenDates.add(date);

    labels.push(date);
    priceData.push(row.price_close ?? null);
    commercialsData.push(row.commercials ?? null);
    nonCommercialsData.push(row.noncommercials ?? null);

    // Artykuły
    if (row.article_title) {
      const sentiment = row.article_sentiment;
      articleDots.push({
        x: date,
        y: row.price_close,
        backgroundColor: sentiment >= 5 ? 'green' : 'red',
        radius: 5,
        article_title: row.article_title,
        article_source: row.article_source
      });
    }

    // Opcje CBOE
    if (row.call_put) {
      optionMarkers.push({
        x: date,
        y: row.price_close,
        pointStyle: 'triangle',
        rotation: 0,
        radius: 7,
        call_put: row.call_put,
        expiration: row.expiration,
        strike_price: row.strike_price,
        last_price: row.last_price,
        volume: row.volume
      });
    }
  }

  if (chart) {
    chart.destroy();
  }

  const ctx = document.getElementById('mainChart').getContext('2d');
  chart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: labels,
      datasets: [
        {
          label: 'Cena',
          data: priceData,
          borderColor: 'blue',
          yAxisID: 'y1',
          tension: 0.1
        },
        {
          label: 'Punkty z artykułów',
          data: articleDots,
          parsing: false,
          showLine: false,
          pointBackgroundColor: ctx => ctx.raw.backgroundColor,
          pointRadius: ctx => ctx.raw.radius,
          yAxisID: 'y1'
        },
        {
          label: 'Opcje (CBOE)',
          data: optionMarkers,
          parsing: false,
          showLine: false,
          pointStyle: ctx => ctx.raw.pointStyle,
          pointRotation: ctx => ctx.raw.rotation,
          pointRadius: ctx => ctx.raw.radius,
          backgroundColor: 'orange',
          yAxisID: 'y1'
        },
        {
          label: 'Commercials',
          data: commercialsData,
          borderColor: 'red',
          yAxisID: 'y2',
          spanGaps: true,
          tension: 0.3
        },
        {
          label: 'Noncommercials',
          data: nonCommercialsData,
          borderColor: 'green',
          yAxisID: 'y2',
          spanGaps: true,
          tension: 0.3
        }
      ]
    },
    options: {
      responsive: true,
      interaction: {
        mode: 'nearest',
        intersect: false
      },
      plugins: {
        tooltip: {
          callbacks: {
            label: function(ctx) {
              const raw = ctx.raw;
              if (raw.article_title) {
                return [`📰 ${raw.article_title}`, `Źródło: ${raw.article_source}`];
              }
              if (raw.call_put) {
                return [
                  `Opcja: ${raw.call_put}`,
                  `Strike: ${raw.strike_price}`,
                  `Cena: ${raw.last_price}`,
                  `Wolumen: ${raw.volume}`,
                  `Wygasa: ${raw.expiration}`
                ];
              }
              return `${ctx.dataset.label}: ${ctx.formattedValue}`;
            }
          }
        }
      },
      scales: {
        y1: {
          position: 'left',
          title: {
            display: true,
            text: 'Cena'
          }
        },
        y2: {
          position: 'right',
          title: {
            display: true,
            text: 'Pozycje (COT)'
          },
          grid: {
            drawOnChartArea: false
          }
        }
      }
    }
  });
}

fetchAssets();
