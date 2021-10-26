#Takes a list of raw 6B pixel data words from the timepix3 ASIC
# and decodes the 16b address into an X, Y pair.
#Constructs a 256-by-256 array and increments array(X,Y) for each packet
#(Ignores all of the data fields)
from astropy.io import fits
import numpy as np
rawfile = ".\\data\\tp3x4_raw.csv"


#transform the 16b address returned by the ASIC to a 2-element list: col, row
def pixadd_2_colrow(pixadd):
    pix = pixadd & 0x7
    superpix = (pixadd>>3) & 0x3f
    eoc = pixadd >> 9
    retval = []
    retval.append(2*eoc + int(pix/4))
    retval.append(superpix*4 + pix%4)
    return retval

#Make an array of 0
array2D = []
for x in range(256):
    array1D = []
    for y in range(256):
        array1D.append(0)
    array2D.append(array1D)
    
#Open the raw data file       
try:
    fhand = open(rawfile)
except Exception as e:
    print (e)
    
for line in fhand:
    #Each entry should be "0x" + 6 bytes + "," so 15 characters long
    if len(line) != 15: 
        print("wrong length data  ", end = '')
        print(line)
        continue
    #strip off the last 4B from the hex string leaving just the header bytes (should be 0xb) and the 2B address
    addr_field_hex = line[:7]
    #strip off the header
    addr_field = int(addr_field_hex,16) & 0xffff
    #print (hex(addr_field))
    #convert to row,col
    addr=pixadd_2_colrow(addr_field)
    #print(addr)
    array2D[addr[0]][addr[1]] +=1
fhand.close() 
    
hdu = fits.PrimaryHDU(array2D)
hdul = fits.HDUList([hdu])
hdul.writeto('.\\data\\tp3_image.fits',overwrite=True)
