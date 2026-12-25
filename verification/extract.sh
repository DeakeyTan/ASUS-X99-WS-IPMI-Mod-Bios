set -eu
dir="$1"
./uefiextract "$dir/X99WSI.CAP" >"$dir/log" 2>&1
for n in Platform Setup; do
 find "$dir/X99WSI.CAP.dump" -path "* $n/*/* PE32 image section/body.bin" -exec cp '{}' "$dir/$n.bin" \;
 ./ifrextractor "$dir/$n.bin" verbose >"$dir/$n.log"
done
