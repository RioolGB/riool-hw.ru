from pathlib import Path
import json,re
from PIL import Image,ImageDraw,ImageFont
root=Path('.')
p=root/'_i18n'
f=p/'source/index.html'
s=f.read_text(encoding='utf8')
if 'data-project="specmanager"' not in s:
    marker='          </article>\n            </div>\n          </div>\n          <div class="portfolio-carousel__controls">'
    extra='''          </article>
          <article class="portfolio-slide" data-project="specmanager">
            <a class="portfolio-slide__link" href="projects/specmanager.html" aria-label="Открыть проект: СпецМенеджер">
              <div class="portfolio-slide__poster"><img src="images/portfolio/projects/specmanager/poster.png" alt="Постер программы «СпецМенеджер»" loading="eager" decoding="sync"></div>
              <div class="portfolio-slide__caption"><div class="portfolio-slide__details"><h3>СпецМенеджер</h3><p>Управление проектными спецификациями и заявками поставщикам в одной локальной базе.</p></div><span aria-hidden="true">Смотреть проект <b>↗</b></span></div>
            </a>
          </article>
            </div>
          </div>
          <div class="portfolio-carousel__controls">'''
    s=s.replace(marker,extra)
    marker='data-carousel-dot="4" aria-label="Проект: Штукатурка" aria-pressed="false"></button>'
    s=s.replace(marker,marker+'\n              <button type="button" class="portfolio-carousel__dot" data-carousel-dot="5" aria-label="Проект: СпецМенеджер" aria-pressed="false"></button>')
    s=s.replace('01 / 05','01 / 06')
    f.write_text(s,encoding='utf8')
# New English cover layouts using the brand and existing authentic project illustrations.
fontdir=Path('C:/Windows/Fonts')
def font(size,bold=False): return ImageFont.truetype(str(fontdir/('segoeuib.ttf' if bold else 'segoeui.ttf')),size)
logo=Image.open('images/logo.png').convert('RGBA')
def base(w,h):
    im=Image.new('RGB',(w,h))
    dr=ImageDraw.Draw(im)
    for y in range(h):
        c=(int(5+11*y/h),int(35+32*y/h),int(31+23*y/h))
        dr.line((0,y,w,y),fill=c)
    for x in range(0,w,64): dr.line((x,0,x,h),fill=(14,63,51),width=1)
    for y in range(0,h,64): dr.line((0,y,w,y),fill=(14,63,51),width=1)
    return im
projects={'doctor':('Doctor’s website','Appointments and medical services'),'nko':('Nonprofit website','Course information and inquiries'),'nutritionist':('Nutritionist website','Client intake and nutrition guidance'),'habits':('Habit tracker','Calendar, streaks and progress'),'plastering':('Plastering services','Service information and measurement requests'),'specmanager':('SpecManager','Specifications and supplier requests')}
for slug,(title,subtitle) in projects.items():
    folder=root/'images/portfolio/projects'/slug
    src=next(folder.glob('screen-01.webp'),None) or next(folder.glob('01_overview*.png'))
    im=base(1200,800);d=ImageDraw.Draw(im)
    brand=logo.copy();brand.thumbnail((180,78));im.paste(brand,(48,30),brand)
    d.text((48,139),title,font=font(58,True),fill='#f0fff8')
    d.text((49,214),subtitle,font=font(27),fill='#80e1bd')
    shot=Image.open(src).convert('RGB');shot.thumbnail((1080,470))
    x=(1200-shot.width)//2;y=285+(470-shot.height)//2
    d.rounded_rectangle((x-8,y-8,x+shot.width+8,y+shot.height+8),radius=15,fill='#143b34',outline='#49bb9d',width=2)
    im.paste(shot,(x,y))
    d.text((48,766),'Original Russian-language project interface',font=font(20),fill='#c0d8cc')
    im.save(folder/'poster-en.png')
im=base(1200,630);d=ImageDraw.Draw(im)
brand=logo.copy();brand.thumbnail((270,116));im.paste(brand,(76,48),brand)
d.text((76,215),'Websites, apps and software',font=font(57,True),fill='#f0fff8')
d.text((76,292),'that solve real problems',font=font(57,True),fill='#9ee9ab')
d.text((78,425),'Veniamin Semerikov  /  Riool',font=font(32),fill='#a8d7c4')
d.text((78,487),'riool-hw.ru',font=font(27),fill='#6de7b8')
im.save('images/og-image-en.png')
