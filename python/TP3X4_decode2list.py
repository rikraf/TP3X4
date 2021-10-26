#Takes a list of raw 6B pixel data words from the timepix3 ASIC
# and decodes the 16b address into an X, Y pair.
#Takes a "acq_mode" value (hard-coded below) from 1 to 6 and decodes the 3 data fields
# accordingly, writing a single output csv with 5 fields: X, Y, data14b, data10b, data4b
#Acq_mode   data14b     data10b     data4b
# 1         ToA         TOT         FTOA
# 2         TOA         dummy       FTOA
# 3         iTOT        EvCount     dummy
# 4         TOA         TOT         HitCount
# 5         TOA         dummy       HitCount
# 6         iTOT        EvCount     HitCOunt

from astropy.io import fits
import numpy as np
rawfile = ".\\data\\tp3x4_raw.csv"
outfile = ".\\data\\tp3x4_list.csv"
#to just write out the data fields without  decoding
skip_decode = 0
#Generate the decode LUTs
#4b LFSR, next lsb = q3 ^ q2
LUT_HC = []
for n in range(16): LUT_HC.append(0)
current_val = 15
LUT_HC[current_val] = 0
for n in range(1,16):
    current_val = (current_val<<1) | (((current_val & 0x8)== 0x8) ^ ((current_val & 0x4)== 0x4))
    current_val = current_val & 0xf
    LUT_HC[current_val] = n
    #print (hex(current_val))

#10b LFSR, next lsb = q9 ^ q6
LUT_TOT = []
for n in range(1024): LUT_TOT.append(0)
current_val = 0x3ff
LUT_TOT[current_val] = 0
for n in range(1,1024):
    current_val = (current_val<<1) | (((current_val & 0x200)== 0x200) ^ ((current_val & 0x40)== 0x40))
    current_val = current_val & 0x3ff
    LUT_TOT[current_val] = n
    #print (current_val, hex(current_val))
    
#14b LFSR, next lsb = q13 ^ q12 ^ q11 ^ q1
LUT_iTOT = []
for n in range(16384): LUT_iTOT.append(0)
current_val = 0x3fff
LUT_iTOT[current_val] = 0
for n in range(1,16384):
    current_val = (current_val<<1) | (((current_val & 0x2000)== 0x2000) ^ ((current_val & 0x1000)== 0x1000) \
    ^ ((current_val & 0x800)== 0x800) ^ ((current_val & 0x2)== 0x2))
    current_val = current_val & 0x3fff
    LUT_iTOT[current_val] = n
    #print (hex(current_val))

#14b Gray
SIZE = 16384
NBITS = 14
MSBMASK = 0x2000
#SIZE = 1024
#NBITS = 10
#MSBMASK = 0x200
LUT_TOA = []
for n in range(SIZE): LUT_TOA.append(0)
LUT_TOA[0] = 0
for n in range(1,SIZE):
    mask = MSBMASK
    gray_val= ((n & MSBMASK) == MSBMASK)
    for b in range(NBITS-1):
        gray_val = gray_val<<1
        gray_val = gray_val | (((n & mask) == mask) ^ (n & ((mask>>1)) == (mask>>1)))
        mask = mask>>1
    #if n<100: print (n, bin(gray_val))
    LUT_TOA[gray_val] = n



def decode_TOA(datain):
    return LUT_TOA[datain]

def decode_iTOT(datain):
    return LUT_iTOT[datain]

def decode_TOT(datain):
    return LUT_TOT[datain]

def decode_HC(datain):
    return LUT_HC[data_in]





#transform the 16b address returned by the ASIC to a 2-element list: col, row
def pixadd_2_colrow(pixadd):
    pix = pixadd & 0x7
    superpix = (pixadd>>3) & 0x3f
    eoc = pixadd >> 9
    retval = []
    retval.append(2*eoc + int(pix/4))
    retval.append(superpix*4 + pix%4)
    return retval

inp = input("Data Acquisition Mode, 1-6 (1)?")
if inp == "": acq_mode = 1
else: acq_mode = int(inp)
    
#Open the raw data file       
try:
    fhandin = open(rawfile)
except Exception as e:
    print (e)

#Open the output data file       
try:
    fhandout = open(outfile, 'w')
except Exception as e:
    print (e)

if (acq_mode == 1):
    fhandout.write("X,Y,TOA,TOT,fTOA\r")
if (acq_mode == 2):
    fhandout.write("X,Y,TOA,dummy,fTOA\r")
if (acq_mode == 3):
    fhandout.write("X,Y,iTOT,EC,dummy\r")
if (acq_mode == 4):
    fhandout.write("X,Y,TOA,TOT,HC\r")
if (acq_mode == 5):
    fhandout.write("X,Y,TOA,dummy,HC\r")
if (acq_mode == 6):
    fhandout.write("X,Y,TOA,EC,HC\r")

num_events = 0    
for line in fhandin:
    #Each entry should be "0x" + 6 bytes + "," so 15 characters long
    if len(line) != 15: 
        print("wrong length data")
        continue
    #strip off the last 4B from the hex string leaving just the header bytes (should be 0xb) and the 2B address
    addr_field_hex = line[:7]
    #strip off the header
    addr_field = int(addr_field_hex,16) & 0xffff
    #print (hex(addr_field))
    #convert to row,col
    addr=pixadd_2_colrow(addr_field)
    x = addr[0]
    y = addr[1]
    #Get each of the data fields, convert to integer
    data_14b_hex = "0x" + line[7:11]
    #print(data_14b_hex)
    data_14b_encoded = (int(data_14b_hex,16)>>2)
    data_10b_hex = "0x" + line[10:13]
    #print(data_10b_hex)
    data_10b_encoded = (int(data_10b_hex,16) & 0x3ff)
    #print(hex(data_10b_encoded))
    data_4b_hex = "0x" + line[13]
    data_4b_encoded = int(data_4b_hex,16)
    #decode according to acq_mode
    data_10b = 0
    data_4b = 0
    if(skip_decode==0):
        if (acq_mode == 3) | (acq_mode == 6): data_14b = decode_iTOT(data_14b_encoded)
        else: data_14b = decode_TOA(data_14b_encoded)
        if (acq_mode == 1) | (acq_mode == 4): data_10b = decode_TOT(data_10b_encoded)
        elif (acq_mode == 3) | (acq_mode == 6): data_10b = decode_TOT(data_10b_encoded)
        if (acq_mode == 1) | (acq_mode == 2): data_4b = data_4b_encoded
        elif (acq_mode > 3): data_4b = decode_HC(data_4b_encoded)
    else:
        data_14b = data_14b_encoded
        data_10b = data_10b_encoded
        data_4b = data_4b_encoded
        
    if(skip_decode==0):
        fhandout.write(str(x) + "," + str(y) + "," + str(data_14b) + "," + str(data_10b) + "," + str(data_4b) + "\r")
    else:
        fhandout.write(str(x) + "," + str(y) + "," + hex(data_14b) + "," + hex(data_10b) + "," + hex(data_4b) + "\r")
    num_events+=1
fhandin.close() 
fhandout.close() 

print(num_events, " events processed")
    
