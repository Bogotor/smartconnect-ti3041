import django.db.models.deletion
from django.db import migrations, models


def conservar_terreno(apps, schema_editor):
    Intento = apps.get_model('core', 'Intento')
    alias = schema_editor.connection.alias
    for pk, terreno_id in Intento.objects.using(alias).values_list('pk', 'punto__terreno_id').iterator():
        Intento.objects.using(alias).filter(pk=pk).update(terreno_id=terreno_id)


class Migration(migrations.Migration):
    dependencies = [('core', '0001_initial')]
    operations = [
        migrations.AddField(
            model_name='intento', name='terreno',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT,
                                    related_name='intentos', to='core.terreno')),
        migrations.RunPython(conservar_terreno, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='intento', name='terreno',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,
                                    related_name='intentos', to='core.terreno')),
        migrations.AddIndex(model_name='intento', index=models.Index(
            fields=['terreno', 'fecha'], name='intento_terreno_fecha')),
        migrations.AddIndex(model_name='intento', index=models.Index(
            fields=['-fecha', '-id'], name='intento_fecha_id_desc')),
    ]
