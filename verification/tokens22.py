from build import u
def entries(b,a):
 i=a+u(b,a+4);k=1;found={}
 while i<a+u(b,a,3):
  z=i; op=b[i]; i+=1
  if op==0x14:
   j=i
   while b[i:i+2]!=b'\0\0': i+=2
   found[k]=(j,b[j:i].decode('utf-16le'))
   i+=2;k+=1
  elif op==0x21:k+=u(b,i,2);i+=2
  elif op==0x22:k+=b[i];i+=1
  elif op==0:
   assert i==a+u(b,a,3)
   return found,k
  else:raise ValueError((hex(op),hex(z)))
