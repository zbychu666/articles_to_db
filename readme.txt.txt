stock-cnbc.bat - uruchom, zeby pobrac artykułu z cnbc

stock-marketwatch-1 - otworz przegladarke
stock-marketwatch-2 - pobierz artykuły z marketwatch

marketwatch - baza z artykułami 



---------------
kod do wprowadzenia do konsoli i pobrania elementów tablicy

const tags = ['h1', 'h2', 'h3'];
const nodes = tags.flatMap(tag => Array.from(document.querySelectorAll(tag)));
const texts = nodes.map(el => el.textContent.trim());
const filtered = texts.filter(t => t.length > 10 && !t.toLowerCase().includes('advertisement'));
console.log([...new Set(filtered)]);
