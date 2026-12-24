package main

// Le strict nécessaire pour parler à SQLite. La bibliothèque standard de Go n'a pas de pilote : cgo appelle directement
// la bibliothèque C du système. En production, préférez un pilote maintenu, comme modernc.org/sqlite.

/*
#cgo LDFLAGS: -lsqlite3
#include <sqlite3.h>
#include <stdlib.h>

// SQLITE_TRANSIENT est une macro que cgo ne sait pas traduire : SQLite recopie le texte, Go peut déplacer le sien.
static int lier_texte(sqlite3_stmt *r, int n, const char *texte, int longueur) {
    return sqlite3_bind_text(r, n, texte, longueur, SQLITE_TRANSIENT);
}
*/
import "C"

import (
	"errors"
	"fmt"
	"unsafe"
)

type base struct{ c *C.sqlite3 }

func ouvrir(chemin string) (*base, error) {
	nom := C.CString(chemin)
	defer C.free(unsafe.Pointer(nom)) // La mémoire du C n'est pas suivie par le ramasse-miettes.
	b := &base{}
	if C.sqlite3_open(nom, &b.c) != C.SQLITE_OK {
		return nil, b.erreur()
	}
	return b, nil
}

func (b *base) erreur() error { return errors.New("SQLite : " + C.GoString(C.sqlite3_errmsg(b.c))) }

// script exécute plusieurs instructions, sans paramètre ni résultat.
func (b *base) script(sql string) error {
	texte := C.CString(sql)
	defer C.free(unsafe.Pointer(texte))
	if C.sqlite3_exec(b.c, texte, nil, nil, nil) != C.SQLITE_OK {
		return b.erreur()
	}
	return nil
}

// demander rend toutes les lignes. Une valeur est un string, un int64 ou nil. Les paramètres ne passent jamais dans le texte SQL.
func (b *base) demander(sql string, parametres ...any) ([][]any, error) {
	texte := C.CString(sql)
	defer C.free(unsafe.Pointer(texte))
	var r *C.sqlite3_stmt
	if C.sqlite3_prepare_v2(b.c, texte, -1, &r, nil) != C.SQLITE_OK {
		return nil, b.erreur()
	}
	defer C.sqlite3_finalize(r)
	for i, p := range parametres {
		switch v := p.(type) {
		case string:
			c := C.CString(v)
			C.lier_texte(r, C.int(i+1), c, C.int(len(v)))
			C.free(unsafe.Pointer(c))
		case int64:
			C.sqlite3_bind_int64(r, C.int(i+1), C.sqlite3_int64(v))
		case nil: // Une valeur non liée est NULL.
		default:
			return nil, fmt.Errorf("type %T non prévu", p)
		}
	}
	var lignes [][]any
	for {
		switch C.sqlite3_step(r) {
		case C.SQLITE_DONE:
			return lignes, nil
		case C.SQLITE_ROW:
			ligne := make([]any, int(C.sqlite3_column_count(r)))
			for i := range ligne {
				n := C.int(i)
				switch C.sqlite3_column_type(r, n) {
				case C.SQLITE_INTEGER:
					ligne[i] = int64(C.sqlite3_column_int64(r, n))
				case C.SQLITE_TEXT:
					ligne[i] = C.GoStringN((*C.char)(unsafe.Pointer(C.sqlite3_column_text(r, n))), C.sqlite3_column_bytes(r, n))
				}
			}
			lignes = append(lignes, ligne)
		default:
			return nil, b.erreur()
		}
	}
}

// changer exécute une instruction et rend le nombre de lignes touchées.
func (b *base) changer(sql string, parametres ...any) (int, error) {
	_, err := b.demander(sql, parametres...)
	return int(C.sqlite3_changes(b.c)), err
}

// transaction : tout, ou rien.
func (b *base) transaction(travail func() error) error {
	if err := b.script("BEGIN IMMEDIATE"); err != nil {
		return err
	}
	if err := travail(); err != nil {
		return errors.Join(err, b.script("ROLLBACK"))
	}
	return b.script("COMMIT")
}
