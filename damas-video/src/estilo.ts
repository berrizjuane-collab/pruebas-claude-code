// Paleta sacada de los colores de consola que usa damas.c:
// 1E/1F fondo azul, 14 amarillo, 11 cian, 12 rojo, 15 blanco, 8 gris,
// 10 verde claro (avisos), 4F rojo de error y 2F verde de victoria.
export const C = {
  negroConsola: '#0b0b0d',
  grisConsola: '#c7c9d1',
  azul: '#0a26b8',
  azulClaro: '#1840e0',
  azulMedio: '#0a1f95',
  azulProfundo: '#030a40',
  azulCasilla: '#0b29bd',
  azulBisel: '#05124f',
  amarillo: '#ffe14d',
  amarilloCasilla: '#f3cf36',
  cian: '#5ef2ff',
  rojo: '#ff4458',
  blanco: '#f6f8ff',
  gris: '#8f9ac4',
  verdeAviso: '#62ff84',
  rojoError: '#c0121f',
  verdeExito: '#0f9a43',
} as const;

export const FUENTE = "'JetBrains Mono', 'DejaVu Sans Mono', monospace";

// Colores de cada ficha: [luz, base, sombra, canto, halo]
export const FICHA: Record<number, [string, string, string, string, string]> = {
  1: ['#ffffff', '#e8edfb', '#9aa6cc', '#6f7ba6', 'rgba(255,255,255,0.55)'],
  2: ['#fff7b8', '#ffd93b', '#b88d12', '#8a6608', 'rgba(255,217,59,0.5)'],
  3: ['#e2feff', '#53e8f6', '#168fa2', '#0d6474', 'rgba(94,242,255,0.75)'],
  4: ['#ffd0d5', '#ff4458', '#a5182b', '#760d1c', 'rgba(255,68,88,0.75)'],
};

export const COLOR_ETIQUETA: Record<string, string> = {
  cian: C.cian,
  rojo: C.rojo,
  blanco: C.blanco,
  amarillo: C.amarillo,
};
