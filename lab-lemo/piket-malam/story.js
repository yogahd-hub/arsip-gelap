// Linimasa: satu sumber kebenaran untuk kamera, dialog, kedipan lampu, fokus, takarir dan suara
// Koordinat: meter; x timur, z selatan (-z = utara, arah koridor); yaw 0 = menghadap utara, +π/2 = barat, −π/2 = timur
import { track, monotone } from '/core/lib.js';
const PI = Math.PI;

export const DUR = 39.0;
export const T = {
  rollIn: .5, title: [1.0, 4.4],
  o1: 2.4, door: [6.6, 10.6], o2: 7.8, o3: 11.9,
  flick: [14.9, 15.4, 15.9],
  notice: [16.6, 23.4], o4: 18.9,
  rise: [23.4, 24.4],
  zoom: [24.5, 25.7], dieSeq: [25.1, 25.3, 25.5],
  figOn: [24.9, 27.0], afFig: [26.0, 26.6],
  hush: [27.0, 28.4], c1: 28.5,
  unzoom: [29.0, 29.6], lookDown: [29.6, 30.4],
  o5: 30.9, hold: [32.0, 34.6], c2: 33.2,
  batBlink: 31.0, recOff: 35.6, endCard: [36.1, 39.0],
};
export const LINES = [
  { id: 'o1', t: T.o1, who: 'ME' }, { id: 'o2', t: T.o2, who: 'ME' }, { id: 'o3', t: T.o3, who: 'ME' },
  { id: 'o4', t: T.o4, who: 'ME' }, { id: 'c1', t: T.c1, who: 'FAR' }, { id: 'o5', t: T.o5, who: 'WH' },
  { id: 'c2', t: T.c2, who: 'NEAR' },
];

export const POS = track([
  [0, [0.1, 2]], [1.2, [0.1, 2]], [6.6, [0.2, -5.2]], [7.6, [0.3, -6.5]], [10.6, [0.3, -6.5]], [11.4, [0.2, -7.9]],
  [16.3, [-0.2, -14.6]], [17.4, [-0.72, -16.0]], [23.4, [-0.72, -16.0]], [24.4, [-0.3, -16.4]], [DUR, [-0.3, -16.4]],
]);
export const YAW = monotone([
  [0, 0.02], [6.4, 0.0], [7.5, -0.72], [10.6, -0.7], [11.6, 0.0], [16.2, 0.05], [17.4, PI / 2], [23.4, PI / 2], [24.4, 0.02], [DUR, 0.02],
]);
export const PITCH = monotone([
  [0, -0.05], [6.4, -0.06], [7.5, -0.34], [10.6, -0.33], [11.5, -0.06], [16.2, -0.06], [17.4, -0.03], [23.4, -0.03], [24.4, -0.02],
  [29.6, -0.02], [30.4, -1.25], [DUR, -1.22],
]);
export const CAMH = monotone([[0, 0], [16.8, 0], [18.2, -0.14], [23.2, -0.14], [24.2, 0], [DUR, 0]]);
export const FOV = monotone([[0, 52], [24.5, 52], [25.7, 24], [29.0, 24], [29.6, 52], [DUR, 52]]);
export const FOCUS = monotone([
  [0, 0.4], [0.8, 0.5], [1.2, 3.5], [1.6, 1.8], [6.4, 4], [7.5, 2.0], [7.9, 1.3], [8.2, 1.65], [10.6, 1.65], [11.5, 6],
  [16.2, 4], [17.4, 0.38], [17.8, 0.9], [18.1, 0.72], [23.4, 0.72], [24.4, 6],
  [25.0, 3], [25.4, 6], [25.7, 60], [26.0, 33.6], [26.6, 33.4], [26.9, 70], [27.2, 5], [27.6, 20], [28.0, 33.6],
  [29.0, 33.6], [29.6, 4], [30.2, 0.6], [30.5, 1.35], [DUR, 1.35],
]);
export const APER = monotone([[0, 3.0], [24.5, 3.0], [25.7, 14], [29.0, 14], [29.6, 3.0], [DUR, 3.0]]);
export const FEAR = monotone([[0, 0.12], [14.5, 0.15], [15.2, 0.4], [17, 0.25], [24.5, 0.3], [26.2, 0.85], [28.6, 0.95], [31, 0.8], [DUR, 0.8]]);
export const HOLD = t => (t > T.hold[0] && t < T.hold[1]) ? 0 : 1;

export const clock = t => t < 20 ? 'PM 11:50' : 'PM 11:51';
export const battery = t => t < T.batBlink ? 1 : 0;
