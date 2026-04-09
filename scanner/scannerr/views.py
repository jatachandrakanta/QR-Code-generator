from django.shortcuts import render
from .models import QRCode
import qrcode
import os
from pyzbar.pyzbar import decode
from PIL import Image
from django.core.files.storage import FileSystemStorage
from io import BytesIO
from django.core.files.base import ContentFile
from django.conf import settings
from django.urls import Path
# Create your views here.
def generate_qr(request):
    qr_image_url=None
    if request.method=="POST":
       mobile_number=request.POST.get("mobile_number")
       data=request.POST.get('qr_data')
       #validate the mobile number
       if not mobile_number or len(mobile_number)!=10 or not mobile_number.isdigit():
           return render(request,'scannerr/generate.html',{'error':'Invalid mobile numer'})
       
       #generate the QR code image data and mobile number

       qr_content=f"{data}|{mobile_number}"
       qr=qrcode.make(qr_content)
       qr_image_io=BytesIO()#create a bytesio stream 
       #save the QR image to qr_image_io
       qr.save(qr_image_io,format='PNG')
       qr_image_io.seek(0)#reset the position of the stream
    

    #define the storage location for the qr code images

       qr_storage_path = os.path.join(settings.MEDIA_ROOT, 'qr_codes')
       fs=FileSystemStorage(location=qr_storage_path,base_url='/media/qr_codes/')
       filename=f"{data}_{mobile_number}.png"
       qr_image_content=ContentFile(qr_image_io.read(),name=filename)
       file_path=fs.save(filename,qr_image_content)
       qr_image_url=fs.url(filename)

       #save the QR code data and mobile number in the database
       QRCode.objects.create(data=data,mobile_number=mobile_number)
    return render(request,"scannerr/generate.html",{'qr_image_url':qr_image_url})
def scan_qr(request):
    result=None
    if request.method=='POST' and request.FILES.get('qr_image'):
        mobile_number=request.POST.get('mobile_number')
        qr_image=request.FILES['qr_image']
        if not mobile_number or len(mobile_number)!=10 or not mobile_number.isdigit():
           return render(request,'scannerr/scanner.html',{'error':'Invalid mobile numer'})
        #save the uploaded image
        fs=FileSystemStorage()
        filename=fs.save(qr_image.name,qr_image)
        image_path=Path(fs.location)/filename
        try:
            #OPEN the image and decode it
            image= Image.open(image_path)
            decoded_objects=decode(image)
            if decoded_objects:
                #get the data from the first decoded object
                qr_content=decoded_objects[0].data.decode('utf-8').strip()
                qr_data,qr_mobile_number=qr_content.split("|")

                #check if the data exists in the QRCODE model with the provided mobile numberf

                qr_entry = QRCode.objects.filter(data=qr_data,mobile_number=qr_mobile_number).first()
                if qr_entry and qr_mobile_number == mobile_number:
                    result="scan succes: Valid QR Code for the provided mobile number"
                    #delete the specific QR code entry from the database
                    qr_entry.delete()

                    #delete the qr code image from the 'media/qr_codes' direvtory
                    qr_image_path=settings.MEDIA_ROOT / 'qr_codes' 
                    f"{qr_data}_{qr_mobile_number}.png"
                    if qr_image_path.exists():
                        qr_image_path.unlink()#delet the qr code

                        #delete the uploaded image from the media folder
                        if image_path.exists():
                            image_path.unlink()
                else:
                        result="scan failed: Invalid QR Code or mobile number mismatch"
            else:
                 result="No qr code detected in the image"        
                 
        except Exception as e:


            result=f"Error processing the image:{str(e)}"
        finally:
             if image_path.exists():
                image_path.unlink()

    return render(request,"scannerr/scanner.html",{'result':result})
