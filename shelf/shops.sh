cd $S/shop; D=$1
i=0; for t in mine dawn horizon; do LANG=C.UTF-8 GEMS=$S/gems ruby shop2.rb $S/themes/$t $D $((19000+i)) > $S/log/shop-$t.log 2>&1 & i=$((i+1)); done; wait
