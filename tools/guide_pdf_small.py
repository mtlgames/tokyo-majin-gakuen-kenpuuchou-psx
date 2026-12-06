"""Compress the searchable guide's page images without changing its text layer.

Uses the same local PyMuPDF install as guide_pdf.py. The lossless PDF remains
the master. Output is installed only after size, text and navigation checks.
"""
from pathlib import Path
import argparse
import hashlib
import io
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'work/guide-pdf-deps'))
import pymupdf as pdf
from PIL import Image


def validate(source, output, dimensions, max_bytes):
    with pdf.open(source) as master, pdf.open(output) as small:
        assert len(master) == len(small) == 99
        assert master.get_toc() == small.get_toc()
        assert master.get_page_labels() == small.get_page_labels()
        probes = []
        text_flags = pdf.TEXTFLAGS_DICT & ~pdf.TEXT_PRESERVE_IMAGES
        for index, page in enumerate(small):
            original = master[index]
            assert page.rect == original.rect
            original_text = original.get_text('dict', flags=text_flags)
            assert page.get_text('dict', flags=text_flags) == original_text, (
                f'Text or positioning changed on page {index + 1}')
            images = page.get_images()
            assert len(images) == 1
            assert list(images[0][2:4]) == dimensions[index]
            assert images[0][8] == 'DCTDecode'
            # Probe an ordinary horizontal line; extraction equality above
            # additionally checks every line, including rotated headings.
            lines = [line for block in original_text['blocks']
                     if block['type'] == 0 for line in block['lines']
                     if tuple(line['dir']) == (1.0, 0.0)]
            candidates = [''.join(s['text'] for s in line['spans']).strip()
                          for line in lines]
            query = next(text for text in sorted(candidates, key=len, reverse=True)
                         if original.search_for(text))
            assert page.search_for(query) == original.search_for(query)
            probes.append({'page': index + 1, 'query': query})
        assert output.stat().st_size <= max_bytes
        qa = ROOT / 'work/qa/guide-pdf-small'
        qa.mkdir(parents=True, exist_ok=True)
        for index in [0, 14, 47, 88, 96]:
            page = small[index]
            page.get_pixmap(matrix=pdf.Matrix(1200 / page.rect.width,
                                             1200 / page.rect.width)).save(
                str(qa / f'page-{index + 1:03d}.png'))
        # Full pixel-density crop of the equipment table, for small-print QA.
        page = small[88]
        clip = pdf.Rect(page.rect.width * .06, page.rect.height * .25,
                        page.rect.width * .94, page.rect.height * .49)
        scale = dimensions[88][1] / page.rect.height
        page.get_pixmap(matrix=pdf.Matrix(scale, scale), clip=clip).save(
            str(qa / 'table-detail.png'))
    with output.open('rb') as handle:
        digest = hashlib.file_digest(handle, 'sha256').hexdigest()
    return {'pages': 99, 'identical_text_and_positions': True,
            'identical_bookmarks_and_labels': True, 'search_probes': probes,
            'image_dimensions': dimensions, 'bytes': output.stat().st_size,
            'pdf_sha256': digest}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'docs/perfect-guide-en.pdf')
    parser.add_argument('--out', type=Path, default=ROOT / 'docs/perfect-guide-en-small.pdf')
    parser.add_argument('--long-edge', type=int, default=3000)
    parser.add_argument('--quality', type=int, default=84)
    parser.add_argument('--max-mb', type=float, default=100)
    args = parser.parse_args()
    assert args.source.resolve() != args.out.resolve(), 'Preserve the master PDF'
    assert args.long_edge > 0 and 1 <= args.quality <= 95 and args.max_mb > 0
    temporary = args.out.with_suffix('.pending.pdf')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    dimensions = []
    with pdf.open(args.source) as doc:
        assert len(doc) == 99
        seen = set()
        for index, page in enumerate(doc):
            images = page.get_images()
            assert len(images) == 1
            xref = images[0][0]
            assert xref not in seen, 'Expected one independent image per page'
            seen.add(xref)
            pix = pdf.Pixmap(doc, xref)
            assert pix.n == 3 and not pix.alpha
            im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
            del pix
            im.thumbnail((args.long_edge, args.long_edge), Image.Resampling.LANCZOS)
            encoded = io.BytesIO()
            im.save(encoded, 'JPEG', quality=args.quality, subsampling=0, optimize=True)
            # Replace only the image stream and its decoder parameters. Page
            # content streams, fonts and explicit ToUnicode maps stay intact.
            doc.update_stream(xref, encoded.getvalue(), compress=False)
            for key, value in {'Filter': '/DCTDecode', 'DecodeParms': 'null',
                               'Width': str(im.width), 'Height': str(im.height),
                               'ColorSpace': '/DeviceRGB', 'BitsPerComponent': '8'}.items():
                doc.xref_set_key(xref, key, value)
            dimensions.append([im.width, im.height])
            if (index + 1) % 10 == 0:
                print(f'Compressed {index + 1}/99 pages', flush=True)
        doc.save(temporary, garbage=4, deflate=True, use_objstms=1)
    print(f'Checking {temporary.stat().st_size / 1_000_000:.1f} MB PDF...', flush=True)
    report = validate(args.source, temporary, dimensions, args.max_mb * 1_000_000)
    report.update({'long_edge': args.long_edge, 'jpeg_quality': args.quality,
                   'chroma_subsampling': '4:4:4', 'source': str(args.source),
                   'output': str(args.out)})
    temporary.replace(args.out)
    (ROOT / 'work/qa/guide-pdf-small/validation.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'{args.out}: {report["bytes"] / 1_000_000:.1f} MB; '
          '99 pages, identical text positions and navigation, 99 searches passed.', flush=True)


if __name__ == '__main__':
    main()
