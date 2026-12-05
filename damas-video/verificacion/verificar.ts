/*
 * npm run verificar
 *
 * 1. Compila y corre las pruebas propias de damas.c (-DMODO_PRUEBA).
 * 2. Compila verificacion/arnes.c, que incluye damas.c sin modificarlo.
 * 3. Ejecuta cada escena de src/guion.json con las funciones del juego y
 *    comprueba lo que el video afirma (códigos, avisos, destinos, ganador).
 * 4. Escribe src/datos/partida.json: los tableros que dibuja el video
 *    salen de aquí, es decir, del propio damas.c.
 */
import { execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const raiz = join(dirname(fileURLToPath(import.meta.url)), '..');
const ruta = (...p: string[]) => join(raiz, ...p);

const NOMBRES: Record<string, number> = { b: 1, n: 2, B: 3, N: 4 };
let fallos = 0;
const falla = (msg: string) => {
  fallos++;
  console.log('  FALLO: ' + msg);
};
const ok = (msg: string) => console.log('  ok  ' + msg);

// 1. Pruebas propias del juego
console.log('Pruebas de damas.c (-DMODO_PRUEBA):');
mkdirSync(ruta('verificacion', 'bin'), { recursive: true });
execFileSync('gcc', ['-Wall', '-std=c99', '-DMODO_PRUEBA', ruta('juego', 'damas.c'), '-o', ruta('verificacion', 'bin', 'pruebas')], { stdio: 'inherit' });
const salidaPruebas = execFileSync(ruta('verificacion', 'bin', 'pruebas')).toString().trim();
if (/Fallos: 0\./.test(salidaPruebas)) ok(salidaPruebas);
else falla(salidaPruebas);

// 2. Arnés
console.log('Compilando el arnés (gcc -Wall -std=c99):');
execFileSync('gcc', ['-Wall', '-std=c99', ruta('verificacion', 'arnes.c'), '-o', ruta('verificacion', 'bin', 'arnes')], { stdio: 'inherit' });
ok('arnes compilado sin errores');

type Paso = {
  linea?: string;
  destinos?: string;
  jugador?: number;
  turno?: number;
  soloVerificar?: boolean;
  espera?: any;
  contiene?: string[];
};
type Escena = { id: string; inicio: 'inicial' | Record<string, string[]>; turno: number; pasos: Paso[] };
const guion: { escenas: Escena[] } = JSON.parse(readFileSync(ruta('src', 'guion.json'), 'utf8'));

const correr = (ordenes: string[]) =>
  execFileSync(ruta('verificacion', 'bin', 'arnes'), { input: ordenes.join('\n') + '\n' })
    .toString()
    .trim()
    .split('\n')
    .map((l) => JSON.parse(l));

const legal = (tablero: number[][], donde: string) => {
  for (let f = 0; f < 8; f++)
    for (let c = 0; c < 8; c++) {
      const v = tablero[f][c];
      if (v !== 0 && (f + c) % 2 !== 0) falla(`${donde}: ficha en casilla clara ${'abcdefgh'[c]}${f + 1}`);
      if (v === 1 && f === 7) falla(`${donde}: peón blanco sin coronar en la fila 8`);
      if (v === 2 && f === 0) falla(`${donde}: peón negro sin coronar en la fila 1`);
    }
};

const partida: any = { generadoCon: 'verificacion/arnes.c + juego/damas.c', escenas: [] };

for (const escena of guion.escenas) {
  console.log(`Escena «${escena.id}»:`);
  const ordenes: string[] = [];
  const indices: { paso: Paso; i: number }[] = [];
  if (escena.inicio === 'inicial') ordenes.push('inicial');
  else {
    ordenes.push('vaciar');
    for (const [ficha, casillas] of Object.entries(escena.inicio))
      for (const cas of casillas) {
        if (!(ficha in NOMBRES)) falla(`ficha desconocida ${ficha}`);
        ordenes.push(`poner ${cas} ${ficha}`);
      }
  }
  ordenes.push(`turno ${escena.turno}`);
  ordenes.push('ganador'); // foto del tablero inicial
  const iFoto = ordenes.length - 1;
  for (const paso of escena.pasos) {
    if (paso.turno) ordenes.push(`turno ${paso.turno}`);
    if (paso.linea) ordenes.push(`linea ${paso.linea}`);
    else ordenes.push(`destinos ${paso.destinos}${paso.jugador ? ' ' + paso.jugador : ''}`);
    indices.push({ paso, i: ordenes.length - 1 });
  }
  const res = correr(ordenes);
  for (const r of res) if (r.error || r.orden === 'desconocida') falla(`orden rechazada: ${JSON.stringify(r)}`);

  const foto = res[iFoto];
  legal(foto.tablero, `${escena.id} (inicio)`);
  if (foto.ganador !== 0) falla(`${escena.id}: la partida ya estaba terminada al empezar`);
  const salidaEscena: any = {
    id: escena.id,
    inicio: { tablero: foto.tablero, turno: foto.turno, fichas: foto.fichas },
    pasos: [],
  };

  for (const { paso, i } of indices) {
    const r = res[i];
    const etiqueta = paso.linea ? `"${paso.linea}"` : `destinos ${paso.destinos}`;
    if (paso.linea) {
      const e = paso.espera ?? {};
      const comprobaciones: [string, any, any][] = [
        ['codigo', e.codigo, r.codigo],
        ['aviso', e.aviso, r.aviso],
        ['comida', e.comida, r.comida],
        ['ganador', e.ganador, r.ganador],
        ['fichas', e.fichas && JSON.stringify(e.fichas), JSON.stringify(r.fichas)],
      ];
      let bien = true;
      for (const [campo, esperado, real] of comprobaciones)
        if (esperado !== undefined && esperado !== real) {
          bien = false;
          falla(`${etiqueta}: ${campo} esperado ${JSON.stringify(esperado)}, damas.c dio ${JSON.stringify(real)}`);
        }
      if (paso.soloVerificar && r.codigo !== 0) falla(`${etiqueta}: un paso soloVerificar no debe mover fichas`);
      legal(r.tablero, `${escena.id} tras ${etiqueta}`);
      if (bien) ok(`${etiqueta} -> código ${r.codigo}${r.aviso ? ` «${r.aviso}»` : ''}${r.comida ? `, come ${r.comida}` : ''}${r.ganador ? `, gana el Jugador ${r.ganador}` : ''}`);
    } else {
      const lista: string[] = r.lista.map((d: any) => d.a);
      if (paso.espera) {
        const a = [...lista].sort().join(' ');
        const b = [...paso.espera].sort().join(' ');
        if (a !== b) falla(`${etiqueta}: esperado [${b}], damas.c acepta [${a}]`);
        else ok(`${etiqueta} = [${a}]`);
      }
      if (paso.contiene) {
        const faltan = paso.contiene.filter((x) => !lista.includes(x));
        if (faltan.length) falla(`${etiqueta}: faltan ${faltan.join(' ')} en [${lista.join(' ')}]`);
        else ok(`${etiqueta} (jugador ${r.jugador}) incluye ${paso.contiene.join(' ')}`);
      }
    }
    if (!paso.soloVerificar) salidaEscena.pasos.push({ ...r, clase: paso.linea ? 'linea' : 'destinos' });
  }
  partida.escenas.push(salidaEscena);
}

mkdirSync(ruta('src', 'datos'), { recursive: true });
writeFileSync(ruta('src', 'datos', 'partida.json'), JSON.stringify(partida, null, 1) + '\n');
if (fallos) {
  console.log(`\n${fallos} fallo(s). partida.json se escribió igual, pero el video NO coincide con damas.c.`);
  process.exit(1);
}
console.log('\nTodo coincide con damas.c. Escrito src/datos/partida.json');
