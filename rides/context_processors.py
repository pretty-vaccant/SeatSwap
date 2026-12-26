def role(request):
    return {"is_coordinator": request.user.has_perm("rides.change_cab")}
