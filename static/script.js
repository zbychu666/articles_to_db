document.addEventListener('DOMContentLoaded', () => {
  const assetSelect = document.getElementById('asset-select');
  const ctx = document.getElementById('mainChart').getContext('2d');
  let chart;

  assetSelect.addEventListener('change', () => {
    const assetId = assetSelect.value;
    if (assetId) fetchAndRenderChart(assetId);
  });

  async function fetchAssets() {
    const res = await fetch('/get_all_assets');
    const assets = await res.json();
    assets.forEach(asset => {
      const option = document.createElement('option');
      option.value = asset.id;
      option.textContent = asset.name;
      assetSelect.appendChild(option);
    });
  }

  async function fetchAndRenderChart(assetId) {
    const res = await fetch(`/asset_data/${assetId}`);
    const rows = await res.json();

    const labels = [];
    const prices = [];
    const commercials = [];
    const noncommercials = [];
    const articlePoints = [];
    const optionPoints = [];

    rows.forEach((row, idx) => {
      const date = row.price_date;
      const close = row.price_close;

      // Oś główna
      labels.push(date);
      prices.push(close);
      commercials.push(row.commercials);
      noncommercials.push(row.noncommercials);

      // Artykuły
      if (Array.isArray(row.articles) && row.articles.length > 0) {
		  
        const combinedTooltip = row.articles
          .map(a => `${a.title} (${a.source})`)
          .join('\n');
        const sentiment = row.articles.some(a => a.sentiment >= 5) ? 'green' : 'red';

        articlePoints.push({
          x: date,
          y: close,
          tooltip: combinedTooltip,
          backgroundColor: sentiment
        });
      }
            // Opcje
      if (Array.isArray(row.options) && row.options.length > 0) {
        row.options.forEach(o => {
          if (o.volume > 100) {
            const border = o.expiration === row.price_date ? 'black' : 'transparent';
            const size = Math.min(12, Math.max(4, o.volume / 200)); // skaluje wielkość

            optionPoints.push({
              x: row.price_date,
              y: o.strike_price,
              backgroundColor: o.call_put === 'C' ? 'green' : 'red',
              borderColor: border,
              radius: size,
              tooltip: `sp: ${o.strike_price} vol: ${o.volume} xp: ${o.expiration} lp : ${o.last_price}`
            });
          }
        });
      }

	  
    });

    // Usuń poprzedni wykres
    if (chart) chart.destroy();

    chart = new Chart(ctx, {
      type: 'line',
      data: {
        labels,
        datasets: [
          {
            label: 'Cena',
            data: prices,
            borderColor: 'black',
            borderWidth: 2,
            tension: 0.3,
            yAxisID: 'y',
          },
         {
			  label: 'Commercials',
			  data: commercials.map((val, i) => ({ x: labels[i], y: val })),
			  borderColor: 'red',
			  backgroundColor: 'red',
			  borderWidth: 2,
			  tension: 0.3,
			  yAxisID: 'y1',
			  spanGaps: true,
			  pointRadius: 2,
			  showLine: true,
			},
			{
			  label: 'Noncommercials',
			  data: noncommercials.map((val, i) => ({ x: labels[i], y: val })),
			  borderColor: 'green',
			  backgroundColor: 'green',
			  borderWidth: 2,
			  tension: 0.3,
			  yAxisID: 'y1',
			  spanGaps: true,
			  pointRadius: 2,
			  showLine: true,
			},
          {
            label: 'Artykuły',
            data: articlePoints.map(p => ({ x: p.x, y: p.y })),
            pointBackgroundColor: articlePoints.map(p => p.backgroundColor),
            pointRadius: 6,
            pointStyle: 'circle',
            showLine: false,
            parsing: false,
            borderColor: 'transparent',
            backgroundColor: 'transparent',
            pointHoverRadius: 8
          },
          {
            label: 'Opcje (volume > 500)',
            data: optionPoints.map(p => ({ x: p.x, y: p.y })),
            pointBackgroundColor: optionPoints.map(p => p.backgroundColor),
            pointBorderColor: optionPoints.map(p => p.borderColor),
            pointRadius: optionPoints.map(p => p.radius),
            pointStyle: 'rect',
            showLine: false,
            parsing: false,
            borderColor: 'transparent',
            backgroundColor: 'transparent',
            pointHoverRadius: 8
          },
		  {
			  label: 'Opcja CALL',
			  data: [],
			  pointStyle: 'rect',
			  pointRadius: 8,
			  backgroundColor: 'green',
			  borderColor: 'transparent',
			  showLine: false,
			  fill: false
			},
			{
			  label: 'Opcja PUT',
			  data: [],
			  pointStyle: 'rect',
			  pointRadius: 8,
			  backgroundColor: 'red',
			  borderColor: 'transparent',
			  showLine: false,
			  fill: false
			},
			{
			  label: 'Opcja (expiration = date)',
			  data: [],
			  pointStyle: 'rect',
			  pointRadius: 8,
			  backgroundColor: 'white',
			  borderColor: 'black',
			  borderWidth: 2,
			  showLine: false,
			  fill: false
			}


        ]
      },
      options: {
        responsive: true,
        interaction: {
          mode: 'nearest',
          intersect: false
        },
        scales: {
          x: {
            type: 'category',
            ticks: { autoSkip: true, maxTicksLimit: 15 }
          },
          y: {
            type: 'linear',
            position: 'left',
            title: { display: true, text: 'Cena' }
          },
          y1: {
            type: 'linear',
            position: 'right',
            title: { display: true, text: 'Pozycje COT' },
            grid: { drawOnChartArea: false }
          }
        },
        plugins: {
          tooltip: {
            callbacks: {
              label: function (ctx) {
                const idx = ctx.dataIndex;
                const datasetLabel = ctx.dataset.label;
                if (datasetLabel === 'Artykuły') {
                  return articlePoints[idx]?.tooltip.split('\n') || '';
                }
                if (datasetLabel === 'Opcje (volume > 500)') {
                  return optionPoints[idx]?.tooltip.split('\n') || '';
                }
                return `${datasetLabel}: ${ctx.formattedValue}`;
              }
            }
          }
        }
      }
    });
  }

  fetchAssets();
  
  fetchAndRenderChart(21);
});
