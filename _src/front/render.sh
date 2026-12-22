#!/bin/bash
# Renders every picture of the house front, the snow globe and the landmarks of the languages into ./out, four at a time (about three hours on
# four processors), then writes the files the site uses. Run it in an empty folder, with Blender's Python module installed:
#   python3 -m venv bl && bl/bin/pip install bpy numpy pillow fonttools brotli && PATH=$PWD/bl/bin:$PATH bash <repo>/_src/front/render.sh
here=$(cd "$(dirname "$0")" && pwd); site=$here/../..
mkdir -p out model
python -c "from fontTools.ttLib import TTFont; t = TTFont('$site/assets/fonts/d-din-pro-700.woff2'); t.flavor = None; t.save('sign.otf')"
{
  for light in day night; do
    echo "globe.py stand $light 900 40 1 sign.otf"; echo "globe.py glass $light 900 56 1"
    echo "globe.py house $light 640 40 1"; echo "niche.py bare $light 576 48 1"
    for shape in low tall; do echo "niche.py $shape $light 576 32 1"; echo "niche.py $shape $light 576 32 1 plain"; done
    for season in winter spring summer autumn; do echo "street.py ground $season $light 4800 20 1"; done
    for season in spring summer autumn; do echo "street.py sill $season $light 576 64 1"; done
    for season in winter summer; do echo "street.py roof $season $light 576 48 1"; done
    for two in broken,bins money,works door,doctor smart,ask; do echo "windows.py $two $light 576 40 1"; echo "windows.py $two $light 576 40 1 plain"; done
  done
  echo "films.py broken,bins,money,works,door,doctor,smart,ask snow"
  for scene in broken bins money works door doctor smart ask; do echo "films.py $scene 576 12 1 1 0 120"; echo "films.py $scene 576 12 1 1 120 240"; done
  for language in de en tr uk ar pl ru vi hi es; do for part in "0 36" "36 72" "72 108"; do echo "landmarks.py $language 520 20 1 $part"; done; done
} | xargs -P 4 -I{} sh -c "python $here/{}"
python "$here/pictures.py" out "$site/assets/img"
python "$here/globe_model.py" shape model && for light in day night; do python "$here/globe_model.py" bake $light model 4; done && python "$here/globe_model.py" pack model "$site/assets/img/globe"
python "$here/film_files.py" windows out/films out "$site/assets"
python "$here/film_files.py" landmarks out/landmarks "$site/assets"
