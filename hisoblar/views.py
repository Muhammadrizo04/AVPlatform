from django.contrib.auth import views as auth_views

from .huquqlar import kirish_sahifasi

KIRISH_YOQ = "Panelga kirish huquqi yo'q"


class KirishView(auth_views.LoginView):
    template_name = "hisoblar/kirish.html"
    redirect_authenticated_user = True

    def form_valid(self, form):
        # Parol to'g'ri bo'lsa ham, rolda birorta bo'lim yoki reviziya o'tkazish huquqi bo'lmasa sessiya ochilmaydi.
        # Revizor kiradi: bosh sahifa uni «Mening reviziyalarim»ga yo'naltiradi.
        user = form.get_user()
        if kirish_sahifasi(user) is None:
            form.add_error(None, KIRISH_YOQ)
            return self.form_invalid(form)
        return super().form_valid(form)


class ChiqishView(auth_views.LogoutView):
    pass
