#Timepix3X4 KCU105 Science Acquisition Program
#v01: first releaase
#v02: kept track of 0x50 resp from each core
#       formatting changes
import time
import datetime
import socket
import string
import sys
import random
import os

logfilename = ".\\data\\tp3x4_raw.csv"
logdata = 1
serno = 0
#save the last 0x50 tick for each core, since they are not necessarily reset together
last_0x50_tick = 4*[0]

#run this under Python 3.x
if (sys.version_info < (3,0)):
	print("Must run under python 3.x")
	quit()
SCI_UDP_port = 60001
max_N_responses = int(8958/6 -1)  # -1 as first six bytes are used for the header

#Set this to print the non-pixel packets
print_service_packets = 0
#Set this to print the pixel packets
print_pixels = 0



def flush_rx_buf():
    dumpcount = 0    
    #How big is the UDP buffer?  This is just guesswork
    while (dumpcount<64):
        try:
            #print (dumpcount)
            dumpbytes = sock.recvfrom(2048)
            dumpcount +=1
        except:
            return
            #break    
    

print ("Timepix3 Four-Chip Data_Acq")

try :
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM) # UDP
    print ("Socket Created")
except socket.error as msg :
    print ('Failed to create socket. Error Code : ' + str(msg[0]) + ' Message ' + msg[1])
    sys.exit()    
sock.settimeout(0.1)

#Need to "bind" socket to MY_UDP_PORT since the KC705 will respond to this port.  So host will send from MY_UDP_PORT, 
# and therefore know to expect a response from MY_UDP_PORT
#Or, use "0" and allow OS to choose a port.  Works only if server (KC705) will learn the response
# port from the command port
try:
    sock.bind(("", SCI_UDP_port))
    #sock.connect(("", SCI_UDP_port))
except socket.error as msg:
    print ('Bind failed. Error Code : ' + str(msg[0]) + ' Message ' + msg[1])
    sys.exit()
     
print ('Socket bind complete')
inp = input('Enter number of events to get (100,000)')
if inp == "": num2get = 100000
else: num2get = int(inp)

while True:
    last_nevents = 0
    flush_rx_buf()
    numevents=0
    if logdata == 1:
        fhand_log = open(logfilename, 'w')
    while(numevents < num2get):
        try:
            OK = 1
            reply = sock.recvfrom(8958)
        except:
            #print ("no reply")
            OK=0
        if OK:
            bytesback = reply[0]
            numbytes = len(reply[0])
            #print ("Bytes Received = " + str(numbytes))
            #The useful data starts 6 bytes in, since two are packet number and 4 bytes elapsed time
            #Each response (pixel or header) is 6B
            #If response is 0xFFFFFFFFFFFF - that means no more data in that packet
            serno = (bytesback[0] + (bytesback[1]<<8)) & 0x3fff
            coreno = bytesback[1]>>6
            time_elapsed = ((bytesback[5]<<24) + (bytesback[4]<<16) + (bytesback[3]<<8) + bytesback[2])*6.4e-9
            print ("UDP packet num " +str(serno) + " core # " + str(coreno) + "  Packet Elapsed time = "+ '{:2.3f}\t'.format(time_elapsed))
            if logdata: fhand_log.write("core" + str(coreno) + "," + "PktNo " + str(serno) + "," + "PktTime " + str(time_elapsed) + "\n")
            for n in range (max_N_responses):
                resp = 0
                #for m in range(6,0,-1):
                for m in range(11,5,-1):
                    resp = resp<<8
                    resp = resp | (bytesback[6*n + m])
                if ((resp>>40) == 0xff):
                    n = max_N_responses -1
                    break
                elif ((resp >> 44) == 0xb):
                #else:
                    numevents += 1
                    if print_pixels: print(n, hex(resp))
                if print_service_packets:
                    print(n, hex(resp))
                if ((resp>>40) == 0x50):
                    this_tick = (resp & 0xffffffffff)
                    print("TIME BETWEEN 0x50 TICKS = " + '{:2.3f}\t'.format((this_tick - last_0x50_tick[coreno]) * 6.4e-3), " usec")
                    last_0x50_tick[coreno] = this_tick
                if logdata == 1:
                    fhand_log.write(hex(resp) + '\r')
            print("Num events this packet = " + str(numevents - last_nevents))
            last_nevents = numevents
            print ("\t\tTotal events = ", numevents)
            time.sleep(.01)
            print("")

    if logdata: fhand_log.close()
    inp = input("Enter to continue or q to quit")
    if inp == "q":quit()