

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import math
import csv
import os
from datetime import datetime

# Optional PDF dependency
try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas
    REPORTLAB_AVAILABLE = True
except Exception:
    REPORTLAB_AVAILABLE = False

# --------------------- Grading Utilities ---------------------
GRADE_DICT = {
    'A': 4.0, 'A-': 3.7, 'B+': 3.3, 'B': 3.0, 'B-': 2.7,
    'C+': 2.3, 'C': 2.0, 'C-': 1.7, 'D': 1.0, 'F': 0.0
}

def marks_to_grade(marks: float) -> str:
    if marks >= 85: return 'A'
    if marks >= 80: return 'A-'
    if marks >= 75: return 'B+'
    if marks >= 70: return 'B'
    if marks >= 65: return 'B-'
    if marks >= 61: return 'C+'
    if marks >= 58: return 'C'
    if marks >= 55: return 'C-'
    if marks >= 50: return 'D'
    return 'F'

# --------------------- OOP Classes ---------------------
class Student:
    def __init__(self, name='', student_id='', phone='', mobile='', email='', guardian=''):
        self._name = name
        self._id = student_id
        self._phone = phone
        self._mobile = mobile
        self._email = email
        self._guardian = guardian

    # getters/setters
    def get_name(self): return self._name
    def set_name(self, v): self._name = v
    def get_id(self): return self._id
    def set_id(self, v): self._id = v
    def get_phone(self): return self._phone
    def set_phone(self, v): self._phone = v
    def get_mobile(self): return self._mobile
    def set_mobile(self, v): self._mobile = v
    def get_email(self): return self._email
    def set_email(self, v): self._email = v
    def get_guardian(self): return self._guardian
    def set_guardian(self, v): self._guardian = v

    def as_dict(self):
        return {
            'name': self._name, 'id': self._id, 'phone': self._phone,
            'mobile': self._mobile, 'email': self._email, 'guardian': self._guardian
        }

    @staticmethod
    def from_dict(d):
        return Student(d.get('name',''), d.get('id',''), d.get('phone',''), d.get('mobile',''), d.get('email',''), d.get('guardian',''))

class Course:
    def __init__(self, name: str, marks: float, credits: float = 3.0):
        self._name = name
        self._marks = float(marks)
        self._credits = float(credits)
        self._grade = marks_to_grade(self._marks)
        self._grade_points = GRADE_DICT.get(self._grade, 0.0)

    # getters/setters
    def get_name(self): return self._name
    def set_name(self, v): self._name = v
    def get_marks(self): return self._marks
    def set_marks(self, v):
        self._marks = float(v)
        self._grade = marks_to_grade(self._marks)
        self._grade_points = GRADE_DICT.get(self._grade, 0.0)
    def get_credits(self): return self._credits
    def set_credits(self, v): self._credits = float(v)
    def get_grade(self): return self._grade
    def get_grade_points(self): return self._grade_points

    def as_dict(self):
        return {'name': self._name, 'marks': self._marks, 'credits': self._credits, 'grade': self._grade, 'grade_points': self._grade_points}

    @staticmethod
    def from_dict(d):
        return Course(d.get('name',''), d.get('marks',0.0), d.get('credits',3.0))

class Semester:
    def __init__(self, name: str):
        self._name = name
        self._courses = []  # list of Course

    def get_name(self): return self._name
    def set_name(self, v): self._name = v
    def add_course(self, course: Course): self._courses.append(course)
    def remove_course(self, course: Course):
        if course in self._courses:
            self._courses.remove(course)
    def get_courses(self): return list(self._courses)

    def compute_gpa(self):
        total_weighted = 0.0
        total_credits = 0.0
        for c in self._courses:
            total_weighted += c.get_grade_points() * c.get_credits()
            total_credits += c.get_credits()
        if math.isclose(total_credits, 0.0):
            return 0.0
        return round(total_weighted / total_credits, 3)

    def as_dict(self):
        return {'name': self._name, 'courses': [c.as_dict() for c in self._courses], 'gpa': self.compute_gpa()}

    @staticmethod
    def from_dict(d):
        s = Semester(d.get('name',''))
        for c in d.get('courses', []):
            s.add_course(Course.from_dict(c))
        return s

class LMSModel:
    def __init__(self):
        self._student = Student()
        self._semesters = []

    def set_student(self, s: Student): self._student = s
    def get_student(self): return self._student
    def add_semester(self, sem: Semester): self._semesters.append(sem)
    def remove_semester(self, index: int):
        if 0 <= index < len(self._semesters): del self._semesters[index]
    def get_semesters(self): return list(self._semesters)

    def compute_cgpa(self):
        total_weighted = 0.0
        total_credits = 0.0
        for sem in self._semesters:
            for c in sem.get_courses():
                total_weighted += c.get_grade_points() * c.get_credits()
                total_credits += c.get_credits()
        if math.isclose(total_credits, 0.0): return 0.0
        return round(total_weighted / total_credits, 3)

    def as_dict(self):
        return {'student': self._student.as_dict(), 'semesters': [s.as_dict() for s in self._semesters], 'cgpa': self.compute_cgpa()}

    @staticmethod
    def from_dict(d):
        m = LMSModel()
        m.set_student(Student.from_dict(d.get('student', {})))
        for s in d.get('semesters', []): m.add_semester(Semester.from_dict(s))
        return m

# --------------------- PDF Helpers ---------------------
def _text_fallback_write(filename: str, lines):
    with open(filename, 'w', encoding='utf-8') as f:
        for ln in lines:
            f.write(ln + '\n')

def write_grade_sheet_pdf_file(filename: str, student: dict, semester: dict):
    if REPORTLAB_AVAILABLE:
        c = canvas.Canvas(filename, pagesize=A4)
        width, height = A4
        margin = 20 * mm
        y = height - margin
        c.setFont('Helvetica-Bold', 16); c.drawString(margin, y, 'Grade Sheet')
        y -= 18
        c.setFont('Helvetica', 10)
        c.drawString(margin, y, f"Student: {student.get('name','')}    ID: {student.get('id','')}")
        y -= 12
        c.drawString(margin, y, f"Email: {student.get('email','')}    Phone: {student.get('phone','')}    Mobile: {student.get('mobile','')}")
        y -= 16
        c.drawString(margin, y, f"Semester: {semester.get('name','')}")
        y -= 12
        c.line(margin, y, width - margin, y); y -= 14
        c.setFont('Helvetica-Bold', 11)
        c.drawString(margin, y, 'Course'); c.drawString(margin+220, y, 'Marks'); c.drawString(margin+280, y, 'Credits'); c.drawString(margin+340, y, 'Grade'); c.drawString(margin+400, y, 'GP')
        y -= 12
        c.setFont('Helvetica', 10)
        for course in semester.get('courses', []):
            if y < margin + 40:
                c.showPage(); y = height - margin
            c.drawString(margin, y, str(course.get('name','')))
            c.drawString(margin+220, y, str(course.get('marks','')))
            c.drawString(margin+280, y, str(course.get('credits','')))
            c.drawString(margin+340, y, str(course.get('grade','')))
            c.drawString(margin+400, y, str(course.get('grade_points','')))
            y -= 12
        y -= 8
        c.setFont('Helvetica-Bold', 11); c.drawString(margin, y, f"Semester GPA: {semester.get('gpa',0.0):.3f}")
        c.save()
    else:
        lines = []
        lines.append('GRADE SHEET')
        lines.append(f"Student: {student.get('name','')}    ID: {student.get('id','')}")
        lines.append(f"Email: {student.get('email','')}    Phone: {student.get('phone','')}    Mobile: {student.get('mobile','')}")
        lines.append('')
        lines.append(f"Semester: {semester.get('name','')}")
        lines.append('')
        lines.append('Course\tMarks\tCredits\tGrade\tGP')
        for course in semester.get('courses', []):
            lines.append(f"{course.get('name','')}\t{course.get('marks','')}\t{course.get('credits','')}\t{course.get('grade','')}\t{course.get('grade_points','')}")
        lines.append('')
        lines.append(f"Semester GPA: {semester.get('gpa',0.0):.3f}")
        _text_fallback_write(filename, lines)

def write_marksheet_pdf_file(filename: str, student: dict, semesters: list, cgpa: float):
    if REPORTLAB_AVAILABLE:
        c = canvas.Canvas(filename, pagesize=A4)
        width, height = A4
        margin = 20 * mm
        y = height - margin
        c.setFont('Helvetica-Bold', 16); c.drawString(margin, y, 'Marksheet')
        y -= 18
        c.setFont('Helvetica', 10)
        c.drawString(margin, y, f"Student: {student.get('name','')}    ID: {student.get('id','')}")
        y -= 12
        c.drawString(margin, y, f"Email: {student.get('email','')}    Phone: {student.get('phone','')}    Mobile: {student.get('mobile','')}")
        y -= 18
        for sem in semesters:
            c.setFont('Helvetica-Bold', 12); c.drawString(margin, y, sem.get('name',''))
            y -= 14
            c.setFont('Helvetica-Bold', 10)
            c.drawString(margin, y, 'Course'); c.drawString(margin+220, y, 'Marks'); c.drawString(margin+280, y, 'Credits'); c.drawString(margin+340, y, 'Grade'); c.drawString(margin+400, y, 'GP')
            y -= 12
            c.setFont('Helvetica', 10)
            for course in sem.get('courses', []):
                if y < margin + 40:
                    c.showPage(); y = height - margin
                c.drawString(margin, y, str(course.get('name','')))
                c.drawString(margin+220, y, str(course.get('marks','')))
                c.drawString(margin+280, y, str(course.get('credits','')))
                c.drawString(margin+340, y, str(course.get('grade','')))
                c.drawString(margin+400, y, str(course.get('grade_points','')))
                y -= 12
            y -= 8
            c.setFont('Helvetica-Bold', 10); c.drawString(margin, y, f"GPA: {sem.get('gpa',0.0):.3f}")
            y -= 18
            if y < margin + 60: c.showPage(); y = height - margin
        c.setFont('Helvetica-Bold', 12); c.drawString(margin, y, f"Final CGPA: {cgpa:.3f}")
        c.save()
    else:
        lines = []
        lines.append('MARKSHEET (All Semesters)')
        lines.append(f"Student: {student.get('name','')}    ID: {student.get('id','')}")
        lines.append('')
        for sem in semesters:
            lines.append(sem.get('name',''))
            lines.append('Course\tMarks\tCredits\tGrade\tGP')
            for course in sem.get('courses', []):
                lines.append(f"{course.get('name','')}\t{course.get('marks','')}\t{course.get('credits','')}\t{course.get('grade','')}\t{course.get('grade_points','')}")
            lines.append(f"GPA: {sem.get('gpa',0.0):.3f}")
            lines.append('')
        lines.append(f"Final CGPA: {cgpa:.3f}")
        _text_fallback_write(filename, lines)

# --------------------- CSV Helpers ---------------------
def export_model_to_csv(filename: str, model: LMSModel):
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Semester', 'Course', 'Marks', 'Credits', 'Grade', 'GradePoints'])
        for sem in model.get_semesters():
            for c in sem.get_courses():
                writer.writerow([sem.get_name(), c.get_name(), c.get_marks(), c.get_credits(), c.get_grade(), c.get_grade_points()])
        writer.writerow([])
        writer.writerow(['CGPA', model.compute_cgpa()])

def import_csv_to_model(filename: str) -> LMSModel:
    model = LMSModel()
    student = Student()  # CSV format doesn't contain student info by default; leave empty
    model.set_student(student)
    sem_map = {}
    with open(filename, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        headers = next(reader, None)
        for row in reader:
            if not row: continue
            if len(row) >= 6:
                sem_name, course_name, marks, credits, grade, gp = row[:6]
                try:
                    marks = float(marks); credits = float(credits)
                except Exception:
                    continue
                if sem_name not in sem_map:
                    sem_map[sem_name] = Semester(sem_name)
                sem_map[sem_name].add_course(Course(course_name, marks, credits))
    for sname, sem in sem_map.items(): model.add_semester(sem)
    return model

# --------------------- GUI Application ---------------------
class MiniLMSApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Mini-LMS (Professional)')
        self.geometry('980x620')
        self.minsize(920, 560)

        self.model = LMSModel()
        # create default 3 semesters
        for i in range(1,4): self.model.add_semester(Semester(f'Semester {i}'))

        self._create_widgets()

    def _create_widgets(self):
        # Student info frame
        info = ttk.LabelFrame(self, text='Student Information', padding=8)
        info.pack(fill='x', padx=10, pady=8)

        labels = ['Name','Student ID','Phone','Mobile','Email','Guardian']
        self.student_entries = {}
        for i, lab in enumerate(labels):
            ttk.Label(info, text=lab).grid(row=0, column=i*2, sticky='w', padx=4)
            e = ttk.Entry(info, width=22)
            e.grid(row=0, column=i*2+1, padx=4, sticky='w')
            self.student_entries[lab.lower().replace(' ','_')] = e

        # Notebook for semesters
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(expand=True, fill='both', padx=10, pady=6)

        self.sem_tabs = []  # each item: dict {frame, tree, gpa_var, inputs}
        for idx, sem in enumerate(self.model.get_semesters()):
            self._build_sem_tab(idx, sem.get_name())

        # bottom controls
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill='x', padx=10, pady=8)

        ttk.Button(btn_frame, text='Generate Grade Sheet (Selected)', command=self.export_grade_pdf).pack(side='left', padx=6)
        ttk.Button(btn_frame, text='Generate Marksheet (All)', command=self.export_marksheet_pdf).pack(side='left', padx=6)
        ttk.Button(btn_frame, text='Export CSV', command=self.export_csv).pack(side='left', padx=6)
        ttk.Button(btn_frame, text='Import CSV', command=self.import_csv).pack(side='left', padx=6)
        ttk.Button(btn_frame, text='Save Session (JSON)', command=self.save_session).pack(side='left', padx=6)
        ttk.Button(btn_frame, text='Load Session (JSON)', command=self.load_session).pack(side='left', padx=6)

        self.cgpa_var = tk.StringVar(value='CGPA: 0.000')
        ttk.Label(btn_frame, textvariable=self.cgpa_var, font=('Segoe UI', 11, 'bold')).pack(side='right', padx=10)

    def _build_sem_tab(self, index: int, sem_name: str):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text=sem_name)

        # input row
        inp = ttk.Frame(frame, padding=6)
        inp.pack(fill='x')
        ttk.Label(inp, text='Course Name').grid(row=0, column=0, padx=4)
        ttk.Label(inp, text='Marks (0-100)').grid(row=0, column=1, padx=4)
        ttk.Label(inp, text='Credits (>0)').grid(row=0, column=2, padx=4)

        en_name = ttk.Entry(inp, width=36)
        en_marks = ttk.Entry(inp, width=12)
        en_credits = ttk.Entry(inp, width=12)
        en_name.grid(row=1, column=0, padx=4, pady=6)
        en_marks.grid(row=1, column=1, padx=4, pady=6)
        en_credits.grid(row=1, column=2, padx=4, pady=6)
        en_credits.insert(0, '3.0')
        ttk.Button(inp, text='Add Course', command=lambda i=index, n=en_name, m=en_marks, c=en_credits: self.add_course(i, n, m, c)).grid(row=1, column=3, padx=8)

        cols = ('Course','Marks','Credits','Grade','GP')
        tree = ttk.Treeview(frame, columns=cols, show='headings', height=10)
        for c in cols:
            tree.heading(c, text=c); tree.column(c, width=140 if c=='Course' else 80, anchor='center')
        tree.pack(fill='both', expand=True, padx=8, pady=6)

        bottom = ttk.Frame(frame)
        bottom.pack(fill='x', padx=8, pady=6)
        gpa_var = tk.StringVar(value='GPA: 0.000')
        ttk.Label(bottom, textvariable=gpa_var, font=('Segoe UI', 10, 'bold')).pack(side='left')
        ttk.Button(bottom, text='Remove Selected', command=lambda i=index, t=tree, gv=gpa_var: self.remove_selected_course(i, t, gv)).pack(side='left', padx=8)

        self.sem_tabs.append({'frame': frame, 'tree': tree, 'gpa_var': gpa_var, 'inputs': {'name': en_name, 'marks': en_marks, 'credits': en_credits}})

    def add_course(self, sem_index: int, name_entry: ttk.Entry, marks_entry: ttk.Entry, credits_entry: ttk.Entry):
        name = name_entry.get().strip()
        marks_s = marks_entry.get().strip(); credits_s = credits_entry.get().strip()
        if not name:
            messagebox.showwarning('Validation', 'Course name cannot be empty.'); return
        try:
            marks = float(marks_s)
        except Exception:
            messagebox.showwarning('Validation', 'Marks must be a number.'); return
        if marks < 0 or marks > 100:
            messagebox.showwarning('Validation', 'Marks must be between 0 and 100.'); return
        try:
            credits = float(credits_s)
        except Exception:
            messagebox.showwarning('Validation', 'Credits must be a number.'); return
        if credits <= 0:
            messagebox.showwarning('Validation', 'Credits must be greater than 0.'); return

        course = Course(name, marks, credits)
        sem = self.model.get_semesters()[sem_index]
        sem.add_course(course)
        tree = self.sem_tabs[sem_index]['tree']
        tree.insert('', 'end', values=(course.get_name(), f"{course.get_marks():.2f}", f"{course.get_credits():.2f}", course.get_grade(), f"{course.get_grade_points():.2f}"))
        self.sem_tabs[sem_index]['gpa_var'].set(f'GPA: {sem.compute_gpa():.3f}')
        self._update_cgpa()

        # clear inputs
        name_entry.delete(0, 'end'); marks_entry.delete(0, 'end'); credits_entry.delete(0, 'end'); credits_entry.insert(0, '3.0')

    def remove_selected_course(self, sem_index: int, tree: ttk.Treeview, gpa_var: tk.StringVar):
        sel = tree.selection()
        if not sel: messagebox.showwarning('Remove', 'No course selected.'); return
        item = sel[0]
        vals = tree.item(item, 'values')
        sem = self.model.get_semesters()[sem_index]
        to_remove = None
        for c in sem.get_courses():
            if (c.get_name() == vals[0] and f"{c.get_marks():.2f}" == vals[1] and f"{c.get_credits():.2f}" == vals[2]):
                to_remove = c; break
        if to_remove: sem.remove_course(to_remove)
        tree.delete(item)
        gpa_var.set(f'GPA: {sem.compute_gpa():.3f}')
        self._update_cgpa()

    def _update_cgpa(self):
        cgpa = self.model.compute_cgpa()
        self.cgpa_var.set(f'CGPA: {cgpa:.3f}')

    def _gather_student(self):
        s = Student(
            name=self.student_entries['name'].get().strip(),
            student_id=self.student_entries['student_id'].get().strip(),
            phone=self.student_entries['phone'].get().strip(),
            mobile=self.student_entries['mobile'].get().strip(),
            email=self.student_entries['email'].get().strip(),
            guardian=self.student_entries['guardian'].get().strip()
        )
        if s.get_email() and ('@' not in s.get_email() or '.' not in s.get_email()):
            messagebox.showwarning('Validation', 'Email must contain "@" and "."'); return None
        return s

    # -------------------- Corrected export_grade_pdf --------------------
    def export_grade_pdf(self):
        try:
            # Securely determine selected tab name
            try:
                current_tab = self.notebook.tab(self.notebook.select(), 'text')
            except Exception:
                current_tab = 'Semester 1'

            student = self._gather_student()
            if student is None: return
            self.model.set_student(student)

            # find semester object
            sems = self.model.get_semesters()
            sem_obj = None
            for s in sems:
                if s.get_name() == current_tab:
                    sem_obj = s
                    break
            if sem_obj is None:
                messagebox.showwarning('Export', f'Selected semester not found: {current_tab}'); return

            # prepare data
            student_data = student.as_dict(); sem_data = sem_obj.as_dict()
            default = f"GradeSheet_{student_data.get('id','student')}_{sem_obj.get_name().replace(' ','')}.pdf"
            fname = filedialog.asksaveasfilename(defaultextension='.pdf', initialfile=default, filetypes=[('PDF files','*.pdf')])
            if not fname: return
            write_grade_sheet_pdf_file(fname, student_data, sem_data)
            messagebox.showinfo('Success', f'Grade sheet saved to:\n{fname}')
        except Exception as e:
            messagebox.showerror('Error', f'Failed to export grade sheet:\n{e}')

    # -------------------- Marksheet export --------------------
    def export_marksheet_pdf(self):
        try:
            student = self._gather_student()
            if student is None: return
            self.model.set_student(student)
            sem_data = [s.as_dict() for s in self.model.get_semesters()]
            cgpa = self.model.compute_cgpa()
            default = f"Marksheet_{student.get_id() or 'student'}.pdf"
            fname = filedialog.asksaveasfilename(defaultextension='.pdf', initialfile=default, filetypes=[('PDF files','*.pdf')])
            if not fname: return
            write_marksheet_pdf_file(fname, student.as_dict(), sem_data, cgpa)
            messagebox.showinfo('Success', f'Marksheet saved to:\n{fname}')
        except Exception as e:
            messagebox.showerror('Error', f'Failed to export marksheet:\n{e}')

    # -------------------- CSV export/import --------------------
    def export_csv(self):
        try:
            student = self._gather_student()
            if student is None: return
            self.model.set_student(student)
            fname = filedialog.asksaveasfilename(defaultextension='.csv', filetypes=[('CSV files','*.csv')])
            if not fname: return
            export_model_to_csv(fname, self.model)
            messagebox.showinfo('Success', f'CSV exported to:\n{fname}')
        except Exception as e:
            messagebox.showerror('Error', f'Failed to export CSV:\n{e}')

    def import_csv(self):
        try:
            fname = filedialog.askopenfilename(filetypes=[('CSV files','*.csv')])
            if not fname: return
            model = import_csv_to_model(fname)
            # replace current model with imported
            self.model = model
            # clear notebook and rebuild
            for widget in self.notebook.winfo_children(): widget.destroy()
            self.sem_tabs.clear()
            for s in self.model.get_semesters():
                self._build_sem_tab(len(self.sem_tabs), s.get_name())
                # populate tree
                ui = self.sem_tabs[-1]
                for c in s.get_courses():
                    ui['tree'].insert('', 'end', values=(c.get_name(), f"{c.get_marks():.2f}", f"{c.get_credits():.2f}", c.get_grade(), f"{c.get_grade_points():.2f}"))
                ui['gpa_var'].set(f'GPA: {s.compute_gpa():.3f}')
            self._update_cgpa()
            messagebox.showinfo('Imported', f'CSV imported successfully from:\n{fname}')
        except Exception as e:
            messagebox.showerror('Error', f'Failed to import CSV:\n{e}')

    # -------------------- JSON Save/Load --------------------
    def save_session(self):
        try:
            student = self._gather_student()
            if student is None: return
            self.model.set_student(student)
            fname = filedialog.asksaveasfilename(defaultextension='.json', filetypes=[('JSON','*.json')])
            if not fname: return
            with open(fname, 'w', encoding='utf-8') as f: json.dump(self.model.as_dict(), f, indent=2)
            messagebox.showinfo('Saved', f'Session saved to:\n{fname}')
        except Exception as e:
            messagebox.showerror('Error', f'Failed to save session:\n{e}')

    def load_session(self):
        try:
            fname = filedialog.askopenfilename(filetypes=[('JSON','*.json')])
            if not fname: return
            with open(fname, 'r', encoding='utf-8') as f: data = json.load(f)
            self.model = LMSModel.from_dict(data)
            # clear and rebuild notebook
            for widget in self.notebook.winfo_children(): widget.destroy()
            self.sem_tabs.clear()
            for s in self.model.get_semesters():
                self._build_sem_tab(len(self.sem_tabs), s.get_name())
                ui = self.sem_tabs[-1]
                for c in s.get_courses():
                    ui['tree'].insert('', 'end', values=(c.get_name(), f"{c.get_marks():.2f}", f"{c.get_credits():.2f}", c.get_grade(), f"{c.get_grade_points():.2f}"))
                ui['gpa_var'].set(f'GPA: {s.compute_gpa():.3f}')
            self._update_cgpa()
            messagebox.showinfo('Loaded', 'Session loaded successfully.')
        except Exception as e:
            messagebox.showerror('Error', f'Failed to load session:\n{e}')

# --------------------- Run ---------------------
if __name__ == '__main__':
    app = MiniLMSApp()
    app.mainloop()

