// Plays a note list with a SoundFont. Every instrument is rendered alone, set to its target level, then mixed with a hall reverb.
// usage: render instruments.sf2 notes.txt out.f32   (48 kHz stereo float)
#define TSF_IMPLEMENTATION
#include "tsf.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define SR 48000
typedef struct { double t; int on, key; float vel; } Ev;
// Freeverb-style hall: eight damped combs, then four all-passes, slightly different on each side
static void hall(const float *in, float *out, long N, int side) {
  static const int C[8] = {1215, 1293, 1390, 1476, 1548, 1623, 1695, 1760}, A[4] = {605, 480, 371, 245};
  float *cb[8], *ab[4], lp[8] = {0}, hp = 0; int ci[8] = {0}, ai[4] = {0};
  for (int k = 0; k < 8; k++) cb[k] = calloc(C[k] + side * 25, 4);
  for (int k = 0; k < 4; k++) ab[k] = calloc(A[k] + side * 25, 4);
  for (long i = 0; i < N; i++) {
    float x = in[i * 2 + side]; hp += .035f * (x - hp); x = (x - hp) * .045f; float y = 0; // keep the low end out of the hall
    for (int k = 0; k < 8; k++) { int L = C[k] + side * 25; float o = cb[k][ci[k]]; y += o; lp[k] = o * .72f + lp[k] * .28f; cb[k][ci[k]] = x + lp[k] * .86f; if (++ci[k] >= L) ci[k] = 0; }
    for (int k = 0; k < 4; k++) { int L = A[k] + side * 25; float o = ab[k][ai[k]], v = y; y = o - v; ab[k][ai[k]] = v + o * .5f; if (++ai[k] >= L) ai[k] = 0; }
    out[i * 2 + side] += y * 1.6f; }
  for (int k = 0; k < 8; k++) free(cb[k]);
  for (int k = 0; k < 4; k++) free(ab[k]);
}
static int cmp(const void *a, const void *b) { const Ev *x = a, *y = b; return x->t < y->t ? -1 : x->t > y->t ? 1 : x->on - y->on; }
int main(int argc, char **argv) {
  if (argc < 4) return 2;
  tsf *f = tsf_load_filename(argv[1]); FILE *in = fopen(argv[2], "r"); if (!f || !in) return 3;
  double total = 0; char line[256]; int bank[32], prog[32], used[32] = {0}, n[32] = {0}; double db[32], pan[32], wet[32]; Ev *ev[32] = {0};
  while (fgets(line, sizeof line, in)) {
    int c, b, p, k; double d, x, w, t, u; float v;
    if (sscanf(line, "E %lf", &total) == 1) continue;
    if (sscanf(line, "C %d %d %d %lf %lf %lf", &c, &b, &p, &d, &x, &w) == 6) { bank[c] = b; prog[c] = p; db[c] = d; pan[c] = x; wet[c] = w; used[c] = 1; continue; }
    if (sscanf(line, "N %d %lf %lf %d %f", &c, &t, &u, &k, &v) == 5) {
      ev[c] = realloc(ev[c], sizeof(Ev) * (n[c] + 2)); ev[c][n[c]++] = (Ev){t, 1, k, v}; ev[c][n[c]++] = (Ev){t + u, 0, k, 0}; }
  }
  long N = (long)(total * SR); float *dry = calloc(N * 2, 4), *rev = calloc(N * 2, 4), *b = malloc(N * 8);
  for (int c = 0; c < 32; c++) {
    if (!used[c] || !n[c]) continue;
    qsort(ev[c], n[c], sizeof(Ev), cmp); tsf_reset(f); tsf_set_output(f, TSF_STEREO_INTERLEAVED, SR, 0); tsf_set_max_voices(f, 96);
    if (bank[c] == 128) tsf_channel_set_presetnumber(f, 0, prog[c], 1); else tsf_channel_set_bank_preset(f, 0, bank[c], prog[c]);
    long pos = 0; int e = 0;
    while (pos < N) {
      while (e < n[c] && ev[c][e].t * SR <= pos) { if (ev[c][e].on) tsf_channel_note_on(f, 0, ev[c][e].key, ev[c][e].vel); else tsf_channel_note_off(f, 0, ev[c][e].key); e++; }
      long m = N - pos < 48 ? N - pos : 48; tsf_render_float(f, b + pos * 2, (int)m, 0); pos += m; }
    // level of the loud half of its playing time
    int B = SR / 4, q = (int)(N / B); double *r = malloc(sizeof(double) * (q + 1)), top = 0, sum = 0; int cnt = 0;
    for (int i = 0; i < q; i++) { double s = 0; for (long j = (long)i * B * 2; j < (long)(i + 1) * B * 2; j++) s += b[j] * b[j]; r[i] = s / (B * 2); if (r[i] > top) top = r[i]; }
    for (int i = 0; i < q; i++) if (r[i] > top * .1) { sum += r[i]; cnt++; }
    double g = cnt ? pow(10, db[c] / 20) / sqrt(sum / cnt + 1e-12) : 0, L = cos((pan[c] + 1) * M_PI / 4) * 1.414, R = sin((pan[c] + 1) * M_PI / 4) * 1.414;
    for (long i = 0; i < N; i++) { float l = b[i * 2] * g * L, a = b[i * 2 + 1] * g * R; dry[i * 2] += l; dry[i * 2 + 1] += a; rev[i * 2] += l * wet[c]; rev[i * 2 + 1] += a * wet[c]; }
    free(r);
  }
  hall(rev, dry, N, 0); hall(rev, dry, N, 1);
  FILE *o = fopen(argv[3], "wb"); fwrite(dry, 8, N, o); fclose(o); return 0;
}
