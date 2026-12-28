/* Score BZ3 entre duas imagens PGM, com variantes. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <glib.h>
#include "fpi-image.h"
#include "fpi-print.h"

static FpImage *load_pgm(const char *path, int scale, int invert, int flip)
{
  FILE *f = fopen(path, "rb");
  char magic[3]; int w, h, maxv;
  if (!f || fscanf(f, "%2s %d %d %d", magic, &w, &h, &maxv) != 4) return NULL;
  fgetc(f);
  unsigned char *data = malloc(w * h);
  if (fread(data, 1, w * h, f) != (size_t)(w * h)) return NULL;
  fclose(f);
  FpImage *img = fp_image_new(w * scale, h * scale);
  for (int y = 0; y < h * scale; y++)
    for (int x = 0; x < w * scale; x++) {
      int sx = x / scale, sy = y / scale;
      if (flip) sx = w - 1 - sx;
      unsigned char v = data[sy * w + sx];
      img->data[y * w * scale + x] = invert ? 255 - v : v;
    }
  img->ppmm = 19.685 * scale;
  free(data);
  return img;
}

static GMainLoop *loop;
static void detected(GObject *src, GAsyncResult *res, gpointer data)
{
  GError *err = NULL;
  fp_image_detect_minutiae_finish(FP_IMAGE(src), res, &err);
  if (err) { printf("  erro: %s\n", err->message); g_error_free(err); }
  g_main_loop_quit(loop);
}

static FpPrint *minutiae(FpImage *img)
{
  loop = g_main_loop_new(NULL, FALSE);
  fp_image_detect_minutiae(img, NULL, detected, NULL);
  g_main_loop_run(loop);
  g_main_loop_unref(loop);
  if (!fp_image_get_minutiae(img)) return NULL;
  FpPrint *print = g_object_new(FP_TYPE_PRINT, "driver", "vfs0090", "device-id", "test", NULL);
  fpi_print_set_type(print, FPI_PRINT_NBIS);
  fpi_print_add_from_image(print, img, NULL);
  return print;
}

int main(int argc, char **argv)
{
  if (argc < 3) { printf("uso: %s a.pgm b.pgm\n", argv[0]); return 1; }
  struct { const char *name; int scale, invert, flip; } variants[] = {
    {"escala2", 2, 0, 0}, {"escala2 invertida", 2, 1, 0},
    {"escala2 flip", 2, 0, 1}, {"escala3", 3, 0, 0},
    {"escala1", 1, 0, 0}, {"escala4", 4, 0, 0},
  };
  for (unsigned i = 0; i < sizeof(variants)/sizeof(variants[0]); i++) {
    FpImage *a = load_pgm(argv[1], variants[i].scale, variants[i].invert, variants[i].flip);
    FpImage *b = load_pgm(argv[2], variants[i].scale, variants[i].invert, variants[i].flip);
    FpPrint *pa = minutiae(a), *pb = minutiae(b);
    if (!pa || !pb) { printf("%-18s sem minucias\n", variants[i].name); continue; }
    GError *err = NULL;
    /* threshold 0 forca score no debug; resultado diz match/no */
    FpiMatchResult r = fpi_print_bz3_match(pa, pb, 12, &err);
    printf("%-18s minucias %d/%d resultado=%d %s\n", variants[i].name,
           (int)fp_image_get_minutiae(a)->len,
           (int)fp_image_get_minutiae(b)->len,
           r, err ? err->message : "");
  }
  return 0;
}
