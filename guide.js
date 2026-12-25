const el = id => document.getElementById(id)
const map = el('map')
const body = document.body
const view = map.viewBox.baseVal
let zoom = 1, drag, moved = false

const islands = el('toggle-islands')
islands.onclick = () => {
  const visible = map.classList.toggle('show-islands')
  islands.setAttribute('aria-pressed', String(visible))
}

function place(x, y) {
  view.x = Math.min(732 - view.width, Math.max(0, x))
  view.y = Math.min(985 - view.height, Math.max(95, y))
}

function scale(factor, x = view.x + view.width / 2, y = view.y + view.height / 2) {
  const next = Math.min(6, Math.max(1, zoom * factor))
  const ratio = zoom / next
  view.width = 732 / next
  view.height = 890 / next
  place(x + (view.x - x) * ratio, y + (view.y - y) * ratio)
  zoom = next
  el('reset').textContent = Math.round(100 * zoom) + '%'
  el('minus').disabled = zoom === 1
  el('plus').disabled = zoom === 6
  map.style.touchAction = zoom > 1 ? 'none' : 'pan-y pinch-zoom'
  map.style.cursor = zoom > 1 ? 'grab' : ''
}

el('plus').onclick = () => scale(1.6)
el('minus').onclick = () => scale(1 / 1.6)
el('reset').onclick = () => scale(1 / zoom)
scale(1)
map.addEventListener('pointerdown', e => {
  moved = false
  if (zoom > 1 && e.isPrimary) {
    drag = {x:e.clientX, y:e.clientY, left:view.x, top:view.y, unit:map.getScreenCTM().a}
  }
})
map.onpointermove = e => {
  if (!drag || !e.isPrimary) return
  const dx = e.clientX - drag.x, dy = e.clientY - drag.y
  if (Math.hypot(dx, dy) < 5 && !moved) return
  moved = true
  map.setPointerCapture(e.pointerId)
  place(drag.left - dx / drag.unit, drag.top - dy / drag.unit)
}
map.onpointercancel = map.onpointerup = () => { drag = null }
map.ondragstart = () => false

function full(on) {
  body.classList.toggle('full', on)
  document.querySelector('main').inert = on
  el('expand').setAttribute('aria-label', on ? 'Закрыть карту' : 'Развернуть карту')
  if (on) el('expand').focus({preventScroll:true})
}
el('expand').onclick = () => full(!body.classList.contains('full'))
el('openMap').onclick = () => full(true)
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && body.classList.contains('full')) full(false)
})
map.addEventListener('click', e => {
  if (moved && e.detail) { e.preventDefault(); return }
  if (e.target.closest('a')) full(false)
})
for (const button of document.querySelectorAll('header [aria-controls]')) {
  const panel = el(button.getAttribute('aria-controls'))
  button.onclick = () => panel.showModal()
  panel.onclick = e => {
    if (e.target.closest('a') || e.target === panel) panel.close()
  }
}

// Keep the point between the fingers stationary while zooming.
let pinch
function fingers(touches) {
  const [a,b] = touches
  const p = new DOMPoint((a.clientX+b.clientX)/2, (a.clientY+b.clientY)/2)
  return {point:p.matrixTransform(map.getScreenCTM().inverse()),
          distance:Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY)}
}
map.addEventListener('touchstart', e => {
  if (e.touches.length !== 2 || !body.classList.contains('full')) return
  drag = null
  moved = true
  pinch = fingers(e.touches)
})
map.addEventListener('touchmove', e => {
  if (!pinch || e.touches.length !== 2) return
  e.preventDefault()
  const {point,distance} = fingers(e.touches)
  place(view.x + pinch.point.x - point.x, view.y + pinch.point.y - point.y)
  scale(distance / pinch.distance, pinch.point.x, pinch.point.y)
  pinch = fingers(e.touches)
}, {passive:false})
map.ontouchcancel = map.ontouchend = () => { pinch = null }

// Match district names in prose without changing links, the legend or the SVG.
const districtForms = {
  'Старый Сплавень': 'Стар(?:ый|ого|ому|ым|ом) Сплав(?:ень|ня|ню|нем|не)|Стар(?:ый|ого|ому|ым|ом) город(?:а|у|ом|е)?',
  'Городской парк «Живые сады»': '(?:Городской парк «)?Жив(?:ые|ых|ым|ыми) сад(?:ы|ов|ам|ами|ах)»?',
  'Скудельная слобода': 'Скудельн(?:ая|ой|ую) слобод(?:а|ы|е|у|ой)|Скудельник(?:и|ов|ам|ами|ах)|Черепк(?:и|ов|ам|ами|ах)',
  'Сухая гавань': 'Сух(?:ая|ой|ую) гаван(?:ь|и|ью)|Исподк(?:и|ов|ам|ами|ах)',
  'Пёстрый Стан': 'П[ёе]стр(?:ый|ого|ому|ым|ом) Стан(?:а|у|ом|е)?|Линялк[аиуе]',
  'Громовище': 'Громовищ(?:е|а|у|ем)|Громы|Шумка',
  'Тавра': 'Тавр(?:а|ы|е|у|ой)|Барахолк[аиуе]',
  'Синекамень': 'Синекам(?:ень|ня|ню|не|нем)|Больш(?:ой|ого|ому|им|ом) порт(?:а|у|ом|е)?',
  'Неугасимый': 'Неугасим(?:ый|ого|ому|ым|ом)|Верф(?:и|ей|ям|ями|ях)',
  'Саламандра': 'Саламандр(?:а|ы|е|у|ой)|Жаров(?:ни|ен|ням|нями|нях)',
  'Агрополис': 'Агрополис(?:а|у|ом|е)?|Агро',
  'Туз и Сын': 'Туз(?:а|у|ом|е)? и Сын(?:а|у|ом|е)?|Выпас(?:а|у|ом|е)?',
  'Берег Альмакура': 'Берег(?:а|у|ом|е)?(?: Альмакура)?',
  'Поцелуй бездны': 'Поцелу(?:й|я|ю|ем|е) бездны|Червив(?:ый|ого|ому|ым|ом)',
  'Горизонт': 'Горизонт(?:а|у|ом|е)?|Нов(?:ый|ого|ому|ым|ом) порт(?:а|у|ом|е)?|Прищеп(?:ки|ок|кам|ками|ках)'
}

const districts = [...map.querySelectorAll('#district-fills .area')].map(area => {
  const name = area.getAttribute('aria-label')
  const label = map.querySelector('a.area:not(#district-fills a)[href="' + area.getAttribute('href') + '"]')
  return {area, label, pattern: districtForms[name] || name}
})
const names = districts.map(d => '(' + d.pattern + ')').join('|')
const mentions = new RegExp('(?<![\\p{L}\\p{N}-])(?:' + names + ')(?![\\p{L}\\p{N}-])', 'gu')
for (const root of document.querySelectorAll('article, #chapters nav, #places ol')) {
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
  const nodes = []
  while (walker.nextNode()) nodes.push(walker.currentNode)
  for (const node of nodes) {
    const text = node.data
    let pos = 0
    const fragment = document.createDocumentFragment()
    for (const match of text.matchAll(mentions)) {
      const index = match.index
      if (match[0].startsWith('Синекам') && /Дарзок[а-я]* $/.test(text.slice(0,index))) continue
      if (match[0].startsWith('Поцелу') && text[index-1] === '«') continue
      const span = document.createElement('span')
      span.className = 'district-mention'
      span.textContent = match[0]
      const district = districts[match.slice(1).findIndex(Boolean)]
      const highlight = active => {
        district.area.classList.toggle('mentioned', active)
        district.label?.classList.toggle('mentioned', active)
      }
      span.onpointerenter = () => highlight(true)
      span.onpointerleave = () => highlight(false)
      fragment.append(text.slice(pos,index), span)
      pos = index + match[0].length
    }
    if (pos) {
      fragment.append(text.slice(pos))
      node.replaceWith(fragment)
    }
  }
}
for (const panel of document.querySelectorAll('dialog')) {
  panel.addEventListener('close', () => {
    for (const part of map.querySelectorAll('.mentioned')) part.classList.remove('mentioned')
  })
}
