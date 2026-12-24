// Presentation only. Every transaction and calculation runs in Python.
const one = selector => document.querySelector(selector)
const all = selector => document.querySelectorAll(selector)
function tabs(selector, select) {
  for (const button of all(selector)) button.onclick = () => {
    for (const item of all(selector)) item.setAttribute('aria-pressed', item === button)
    select(button.dataset)
  }
}
tabs('[data-months]', ({months}) => {
  for (const plot of all('[data-plot]')) plot.hidden = plot.dataset.plot !== months
})

const stateForm = one('#state')
if (stateForm) {
  const search = one('.search input')
  const rows = all('tbody tr')
  function filter() {
    if (!rows.length) return
    const kind = one('[data-filter][aria-pressed=true]').dataset.filter
    const query = search.value.trim().toLowerCase()
    let count = 0
    for (const row of rows) {
      row.hidden = (kind !== 'all' && row.dataset.kind !== kind) || !row.cells[0].textContent.toLowerCase().includes(query)
      if (!row.hidden) count++
    }
    one('#none').hidden = count > 0
    one('.table-note').textContent = 'Showing ' + count + ' of ' + rows.length + ' transactions'
  }
  search.oninput = filter
  tabs('[data-filter]', filter)
  one('.period select').onchange = e => {
    stateForm.elements.period.value = e.target.value
    const input = document.createElement('input')
    input.type = 'hidden'
    input.name = 'action'
    input.value = 'period'
    stateForm.append(input)
    stateForm.submit()
  }
  const entry = one('#entry')
  one('#add').onclick = () => one('#editor').showModal()
  tabs('.type button', ({kind}) => {
    entry.elements.kind.value = kind
    entry.classList.toggle('income', kind === 'income')
  })
  for (const button of all('[data-close]')) button.onclick = () => button.closest('dialog').close()
  for (const button of all('[data-remove]')) button.onclick = () => {
    const dialog = one('#confirm')
    dialog.querySelector('p').textContent = button.getAttribute('aria-label') + '? This action is permanent.'
    dialog.querySelector('[name=id]').value = button.dataset.remove
    dialog.querySelector('[name=index]').value = button.closest('tr').dataset.index
    dialog.showModal()
  }
  const budgetDialog = one('#budget-editor')
  const budgetForm = one('#budget-form')
  const addBudget = one('#add-budget')
  if (addBudget && budgetDialog && budgetForm) {
    addBudget.onclick = () => {
      budgetForm.reset()
      budgetDialog.querySelector('h2').textContent = 'Set monthly budget'
      budgetDialog.showModal()
    }
  }
  for (const button of all('[data-budget-edit]')) button.onclick = () => {
    if (!budgetDialog || !budgetForm) return
    budgetForm.elements.category.value = button.dataset.category
    budgetForm.elements.amount.value = button.dataset.amount
    budgetDialog.querySelector('h2').textContent = 'Edit budget'
    budgetDialog.showModal()
  }
  for (const button of all('[data-budget-remove]')) button.onclick = () => {
    const dialog = one('#confirm-budget')
    if (!dialog) return
    dialog.querySelector('p').textContent = button.getAttribute('aria-label') + '? This action is permanent.'
    dialog.querySelector('[name=budget_id]').value = button.dataset.budgetRemove
    dialog.showModal()
  }
  for (const form of all('dialog form')) form.onsubmit = () => {
    for (const input of stateForm.querySelectorAll('input')) form.append(input.cloneNode())
    form.querySelector('button.primary,button.danger').disabled = true
  }
}
