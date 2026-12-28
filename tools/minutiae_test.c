/* Testa deteccao de minucias numa imagem PGM com variantes de tratamento. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <glib.h>
#include <fprint.h>
#include "fpi-image.h"

static guchar *load_pgm(const char *path, int *w, int *h)
{
  FILE *f = fopen(path, "rb");
  char magic[3];
  int maxv;
  if (!f || fscanf(f, "%2s %d %d %d", magic, w, h, &maxv) != 4)
    return NULL;
  fgetc(f);
  guchar *data = g_malloc(*w * *h);
  if (fread(data, 1, *w * *h, f) != (size_t)(*w * *h))
    return NULL;
  fclose(f);
  return data;
}

static int cmp_uchar(const void *a, const void *b)
{
  return *(const guchar *)a - *(const guchar *)b;
}

static void stretch(guchar *d, int n, double lo_pct, double hi_pct)
{
  guchar *sorted = g_memdup(d, n);
  qsort(sorted, n, 1, cmp_uchar);
  int lo = sorted[(int)(n * lo_pct)];
  int hi = sorted[(int)(n * hi_pct)];
  g_free(sorted);
  if (hi <= lo) return;
  for (int i = 0; i < n; i++)
    {
      int v = (d[i] - lo) * 255 / (hi - lo);
      d[i] = v < 0 ? 0 : v > 255 ? 255 : v;
    }
}

static void done_cb(GObject *src, GAsyncResult *res, gpointer data)
{
  GError *error = NULL;
  fp_image_detect_minutiae_finish(FP_IMAGE(src), res, &error);
  if (error)
    fprintf(stderr, "erro deteccao: %s\n", error->message);
  g_main_loop_quit((GMainLoop *)data);
}

static void test_variant(const char *name, const guchar *src, int w, int h,
                         double ppmm, int invert, int do_stretch, int scale)
{
  int W = w * scale, H = h * scale;
  FpImage *img = fp_image_new(W, H);
  for (int y = 0; y < H; y++)
    for (int x = 0; x < W; x++)
      {
        guchar v = src[(y / scale) * w + (x / scale)];
        img->data[y * W + x] = invert ? 255 - v : v;
      }
  if (do_stretch)
    stretch(img->data, W * H, 0.02, 0.98);
  img->ppmm = ppmm * scale;

  GMainLoop *loop = g_main_loop_new(NULL, FALSE);
  fp_image_detect_minutiae(img, NULL, done_cb, loop);
  g_main_loop_run(loop);
  g_main_loop_unref(loop);
  GPtrArray *minutiae = fp_image_get_minutiae(img);
  printf("%-28s ppmm=%5.1f minucias=%u\n", name, img->ppmm,
         minutiae ? minutiae->len : 0);
  g_object_unref(img);
}

int main(int argc, char **argv)
{
  int w, h;
  guchar *data = load_pgm(argv[1], &w, &h);
  if (!data) { fprintf(stderr, "sem imagem\n"); return 1; }
  printf("imagem %dx%d\n", w, h);
  test_variant("original", data, w, h, 19.685, 0, 0, 1);
  test_variant("original ppmm 0", data, w, h, 0, 0, 0, 1);
  test_variant("invertida", data, w, h, 19.685, 1, 0, 1);
  test_variant("stretch", data, w, h, 19.685, 0, 1, 1);
  test_variant("stretch+invertida", data, w, h, 19.685, 1, 1, 1);
  test_variant("escala2x", data, w, h, 19.685, 0, 0, 2);
  test_variant("escala2x+stretch", data, w, h, 19.685, 0, 1, 2);
  test_variant("escala2x+stretch+inv", data, w, h, 19.685, 1, 1, 2);
  test_variant("ppmm 9.84", data, w, h, 9.84, 0, 1, 1);
  test_variant("ppmm 39.37", data, w, h, 39.37, 0, 1, 1);
  test_variant("escala3x+stretch", data, w, h, 19.685, 0, 1, 3);
  test_variant("escala4x+stretch", data, w, h, 19.685, 0, 1, 4);
  test_variant("escala2x ppmm19.7", data, w, h, 9.84, 0, 1, 2);
  test_variant("escala3x ppmm19.7", data, w, h, 6.56, 0, 1, 3);
  return 0;
}
