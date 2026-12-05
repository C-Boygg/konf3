# Записать исходный массив в ячейки 512-514.
load,512,r0
load,11,r1
write,r0,r1
load,513,r0
load,42,r1
write,r0,r1
load,514,r0
load,999,r1
write,r0,r1
# Скопировать его в ячейки 515-517.
load,512,r0
read,r2,r0,0
load,515,r1
write,r1,r2
read,r2,r0,1
load,516,r1
write,r1,r2
read,r2,r0,2
load,517,r1
write,r1,r2
