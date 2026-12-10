from django.db import migrations

# 2026-12-10 요청: 9UP 프로젝트 설명의 마케팅 비용을 이력서와 같은 값(2.8억)으로 맞춤
OLD, NEW = "마케팅 비용 3억 →", "마케팅 비용 2.8억 →"


def forwards(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    for p in Project.objects.filter(description__contains=OLD):
        p.description = p.description.replace(OLD, NEW)
        p.save(update_fields=["description"])


def backwards(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    for p in Project.objects.filter(description__contains=NEW):
        p.description = p.description.replace(NEW, OLD)
        p.save(update_fields=["description"])


class Migration(migrations.Migration):
    dependencies = [("projects", "0006_alter_project_company")]
    operations = [migrations.RunPython(forwards, backwards)]
