# An export of seqrec-lab for the tests

`export/` is what `seqrec export-model` wrote from the train file of a made-up shop, `../shop_fixture.py`, for `../test_vectors_from.py`. The model has 8 dimensions and one block in place of 256 and two, which makes it 50 kB. It was made with seqrec-lab at 7a47ce9:

```bash
mkdir /tmp/shop && (cd tools/bundle && uv run python shop_fixture.py /tmp/shop)
git clone https://github.com/sHyanorn/seqrec-lab && cd seqrec-lab && git checkout 7a47ce9
sed -i 's/blocks = [23], dim = 256/blocks = 1, dim = 8/' configs/plans/m3-final-video-games.toml
uv sync --locked --extra cpu
uv run seqrec compare /tmp/shop/Shop.train.csv.gz --arms sasrec-ce --settings video-games --max-epochs 20 --device cpu
uv run seqrec export-model /tmp/shop/Shop.train.csv.gz --device cpu    # own/Shop.train/export/230ef81d47fc
```
