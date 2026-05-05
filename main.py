import tkinter as tk
from tkinter import ttk, messagebox
import json
from pathlib import Path
from datetime import datetime

EXPENSES_FILE = Path("expenses.json")

CATEGORIES = ["еда", "транспорт", "развлечения", "здоровье", "одежда", "другое"]


class ExpenseTracker:
    def __init__(self, root):
        self.root = root
        self.root.title("Expense Tracker")
        self.root.geometry("900x600")
        self.root.resizable(True, True)

        self.expenses = self.load_expenses()
        self.filtered_expenses = self.expenses.copy()

        self._create_widgets()
        self._refresh_table()

    def _create_widgets(self):
        # Форма добавления
        form_frame = ttk.LabelFrame(self.root, text="Добавить расход", padding="10")
        form_frame.pack(fill=tk.X, padx=5, pady=5)

        # Сумма
        ttk.Label(form_frame, text="Сумма:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.amount_var = tk.StringVar()
        self.amount_entry = ttk.Entry(form_frame, textvariable=self.amount_var, width=15)
        self.amount_entry.grid(row=0, column=1, padx=5, pady=2)

        # Категория
        ttk.Label(form_frame, text="Категория:").grid(row=0, column=2, sticky=tk.W, padx=5, pady=2)
        self.category_var = tk.StringVar(value=CATEGORIES[0])
        self.category_combo = ttk.Combobox(
            form_frame, textvariable=self.category_var,
            values=CATEGORIES, state="readonly", width=15
        )
        self.category_combo.grid(row=0, column=3, padx=5, pady=2)

        # Дата
        ttk.Label(form_frame, text="Дата (ДД.ММ.ГГГГ):").grid(row=0, column=4, sticky=tk.W, padx=5, pady=2)
        self.date_var = tk.StringVar(value=datetime.now().strftime("%d.%m.%Y"))
        self.date_entry = ttk.Entry(form_frame, textvariable=self.date_var, width=15)
        self.date_entry.grid(row=0, column=5, padx=5, pady=2)

        # Кнопка добавления
        add_btn = ttk.Button(form_frame, text="➕ Добавить расход", command=self.add_expense)
        add_btn.grid(row=0, column=6, padx=10, pady=2)

        # Панель фильтрации
        filter_frame = ttk.LabelFrame(self.root, text="Фильтры", padding="10")
        filter_frame.pack(fill=tk.X, padx=5, pady=5)

        # Фильтр по категории
        ttk.Label(filter_frame, text="Категория:").grid(row=0, column=0, sticky=tk.W, padx=5)
        self.filter_category_var = tk.StringVar(value="все")
        filter_cat_combo = ttk.Combobox(
            filter_frame, textvariable=self.filter_category_var,
            values=["все"] + CATEGORIES, state="readonly", width=15
        )
        filter_cat_combo.grid(row=0, column=1, padx=5)
        filter_cat_combo.bind("<<ComboboxSelected>>", lambda e: self._apply_filters())

        # Фильтр по дате "с"
        ttk.Label(filter_frame, text="Дата с:").grid(row=0, column=2, sticky=tk.W, padx=5)
        self.filter_date_from_var = tk.StringVar()
        self.filter_date_from = ttk.Entry(filter_frame, textvariable=self.filter_date_from_var, width=12)
        self.filter_date_from.grid(row=0, column=3, padx=5)

        # Фильтр по дате "по"
        ttk.Label(filter_frame, text="Дата по:").grid(row=0, column=4, sticky=tk.W, padx=5)
        self.filter_date_to_var = tk.StringVar()
        self.filter_date_to = ttk.Entry(filter_frame, textvariable=self.filter_date_to_var, width=12)
        self.filter_date_to.grid(row=0, column=5, padx=5)

        # Кнопки фильтрации
        apply_btn = ttk.Button(filter_frame, text="🔍 Применить", command=self._apply_filters)
        apply_btn.grid(row=0, column=6, padx=5)

        clear_btn = ttk.Button(filter_frame, text="✖ Сбросить", command=self._clear_filters)
        clear_btn.grid(row=0, column=7, padx=5)

        # Таблица расходов
        table_frame = ttk.LabelFrame(self.root, text="Расходы", padding="5")
        table_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        columns = ("date", "category", "amount")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=12)

        self.tree.heading("date", text="Дата")
        self.tree.heading("category", text="Категория")
        self.tree.heading("amount", text="Сумма")

        self.tree.column("date", width=120, anchor=tk.CENTER)
        self.tree.column("category", width=150, anchor=tk.CENTER)
        self.tree.column("amount", width=150, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Кнопка удаления
        btn_frame = ttk.Frame(table_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        delete_btn = ttk.Button(btn_frame, text="🗑 Удалить выбранное", command=self.delete_expense)
        delete_btn.pack(side=tk.RIGHT, padx=5)

        # Панель итогов
        summary_frame = ttk.LabelFrame(self.root, text="Итого", padding="10")
        summary_frame.pack(fill=tk.X, padx=5, pady=5)

        self.summary_var = tk.StringVar(value="Всего расходов: 0.00 руб.")
        ttk.Label(summary_frame, textvariable=self.summary_var, font=("Arial", 12, "bold")).pack()

        # Статус-бар
        self.status_var = tk.StringVar(value="Готов к работе")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    def load_expenses(self):
        try:
            if EXPENSES_FILE.exists():
                with open(EXPENSES_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
        except (json.JSONDecodeError, IOError):
            messagebox.showwarning("Ошибка", "Не удалось загрузить расходы. Создан новый файл.")
        return []

    def save_expenses(self):
        with open(EXPENSES_FILE, "w", encoding="utf-8") as f:
            json.dump(self.expenses, f, indent=2, ensure_ascii=False)

    def _validate_amount(self, amount_str):
        try:
            amount = float(amount_str)
            if amount <= 0:
                return False, "Сумма должна быть положительным числом."
            return True, amount
        except ValueError:
            return False, "Сумма должна быть числом."

    def _validate_date(self, date_str):
        try:
            datetime.strptime(date_str, "%d.%m.%Y")
            return True, date_str
        except ValueError:
            return False, "Дата должна быть в формате ДД.ММ.ГГГГ."

    def add_expense(self):
        amount_str = self.amount_var.get().strip()
        category = self.category_var.get()
        date_str = self.date_var.get().strip()

        valid, result = self._validate_amount(amount_str)
        if not valid:
            messagebox.showwarning("Валидация", result)
            return

        valid, result = self._validate_date(date_str)
        if not valid:
            messagebox.showwarning("Валидация", result)
            return

        expense = {
            "amount": round(result, 2) if isinstance(result, float) else result,
            "category": category,
            "date": date_str
        }

        self.expenses.append(expense)
        self.save_expenses()
        self._apply_filters()

        self.amount_var.set("")
        self.status_var.set(f"Добавлен расход: {expense['amount']} руб., {expense['category']}")

    def _apply_filters(self):
        category_filter = self.filter_category_var.get()
        date_from = self.filter_date_from_var.get().strip()
        date_to = self.filter_date_to_var.get().strip()

        self.filtered_expenses = self.expenses.copy()

        # Фильтр по категории
        if category_filter != "все":
            self.filtered_expenses = [
                e for e in self.filtered_expenses
                if e["category"] == category_filter
            ]

        # Фильтр по дате "с"
        if date_from:
            try:
                from_date = datetime.strptime(date_from, "%d.%m.%Y")
                self.filtered_expenses = [
                    e for e in self.filtered_expenses
                    if datetime.strptime(e["date"], "%d.%m.%Y") >= from_date
                ]
            except ValueError:
                messagebox.showwarning("Ошибка", "Неверный формат даты «с».")
                return

        # Фильтр по дате "по"
        if date_to:
            try:
                to_date = datetime.strptime(date_to, "%d.%m.%Y")
                self.filtered_expenses = [
                    e for e in self.filtered_expenses
                    if datetime.strptime(e["date"], "%d.%m.%Y") <= to_date
                ]
            except ValueError:
                messagebox.showwarning("Ошибка", "Неверный формат даты «по».")
                return

        self._refresh_table()
        self._update_summary()

    def _clear_filters(self):
        self.filter_category_var.set("все")
        self.filter_date_from_var.set("")
        self.filter_date_to_var.set("")
        self.filtered_expenses = self.expenses.copy()
        self._refresh_table()
        self._update_summary()
        self.status_var.set("Фильтры сброшены")

    def _refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        for exp in self.filtered_expenses:
            self.tree.insert("", tk.END, values=(exp["date"], exp["category"], f"{exp['amount']:.2f}"))

    def _update_summary(self):
        total = sum(exp["amount"] for exp in self.filtered_expenses)
        self.summary_var.set(f"Всего расходов: {total:.2f} руб. (записей: {len(self.filtered_expenses)})")

    def delete_expense(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Выбор", "Выберите запись для удаления.")
            return

        if messagebox.askyesno("Удаление", "Удалить выбранную запись?"):
            item = self.tree.item(selected[0])
            values = item["values"]
            date, category, amount = values[0], values[1], float(values[2])

            for exp in self.expenses:
                if (exp["date"] == date and
                    exp["category"] == category and
                    abs(exp["amount"] - amount) < 0.001):
                    self.expenses.remove(exp)
                    self.save_expenses()
                    self._apply_filters()
                    self.status_var.set(f"Запись удалена: {amount} руб., {category}")
                    return

if __name__ == "__main__":
    root = tk.Tk()
    app = ExpenseTracker(root)
    root.mainloop()