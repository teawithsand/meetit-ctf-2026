#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_BOOKS 8
#define TITLE_LEN 64
#define AUTHOR_LEN 64
#define SUMMARY_LEN 128

typedef struct Book Book;
typedef void (*CardRenderer)(Book *book);

struct Book {
    char title[TITLE_LEN];
    char author[AUTHOR_LEN];
    char summary[SUMMARY_LEN];
    CardRenderer renderer;
};

typedef struct {
    Book *books[MAX_BOOKS];
    size_t active_count;
} Library;

static void trim_newline(char *buffer) {
    size_t length = strlen(buffer);
    if (length > 0 && buffer[length - 1] == '\n') {
        buffer[length - 1] = '\0';
    }
}

static int read_line(char *buffer, size_t size) {
    if (fgets(buffer, (int)size, stdin) == NULL) {
        return 0;
    }
    trim_newline(buffer);
    return 1;
}

static int read_int(void) {
    char buffer[32];
    char *end = NULL;
    long value;

    if (!read_line(buffer, sizeof(buffer))) {
        return -1;
    }
    value = strtol(buffer, &end, 10);
    if (end == buffer) {
        return -1;
    }
    while (*end != '\0') {
        if (!isspace((unsigned char)*end)) {
            return -1;
        }
        end++;
    }
    return (int)value;
}

static void prompt_text(const char *label, char *buffer, size_t size) {
    printf("%s", label);
    if (!read_line(buffer, size)) {
        puts("input closed");
        exit(0);
    }
}

static int prompt_slot(void) {
    int slot;

    puts("slot (0-7):");
    slot = read_int();
    if (slot < 0 || slot >= MAX_BOOKS) {
        puts("invalid slot");
        return -1;
    }
    return slot;
}

static void refresh_spooler_status(void) {
    system("/bin/true");
}

static void render_catalog_card(Book *book) {
    puts("catalog card");
    printf("title: %s\n", book->title);
    printf("author: %s\n", book->author);
    printf("summary: %s\n", book->summary);
}

static void add_book(Library *library) {
    int slot;
    Book *book;

    slot = prompt_slot();
    if (slot < 0) {
        return;
    }
    if (library->books[slot] != NULL) {
        puts("slot already in use");
        return;
    }

    book = calloc(1, sizeof(*book));
    if (book == NULL) {
        puts("allocation failed");
        return;
    }

    book->renderer = render_catalog_card;
    prompt_text("title: ", book->title, sizeof(book->title));
    prompt_text("author: ", book->author, sizeof(book->author));
    prompt_text("summary: ", book->summary, sizeof(book->summary));

    library->books[slot] = book;
    library->active_count++;
    puts("book stored");
}

static void edit_summary(Library *library) {
    int slot;
    int length;
    char updated[256];
    Book *book;

    slot = prompt_slot();
    if (slot < 0) {
        return;
    }

    book = library->books[slot];
    if (book == NULL) {
        puts("slot is empty");
        return;
    }

    puts("replacement length (1-256):");
    length = read_int();
    if (length <= 0 || length > (int)sizeof(updated)) {
        puts("invalid replacement length");
        return;
    }

    prompt_text("replacement summary: ", updated, sizeof(updated));
    memcpy(book->summary, updated, (size_t)length);

    if ((size_t)length < sizeof(book->summary)) {
        book->summary[length] = '\0';
    } else {
        book->summary[sizeof(book->summary) - 1] = '\0';
    }

    puts("summary updated");
}

static void list_books(const Library *library) {
    int index;
    int seen = 0;

    puts("catalog:");
    for (index = 0; index < MAX_BOOKS; index++) {
        if (library->books[index] == NULL) {
            continue;
        }
        printf("[%d] %s by %s\n", index, library->books[index]->title, library->books[index]->author);
        seen = 1;
    }
    if (!seen) {
        puts("(empty)");
    }
}

static void view_book(const Library *library) {
    int slot;
    Book *book;

    slot = prompt_slot();
    if (slot < 0) {
        return;
    }
    book = library->books[slot];
    if (book == NULL) {
        puts("slot is empty");
        return;
    }

    printf("title: %s\n", book->title);
    printf("author: %s\n", book->author);
    printf("summary: %s\n", book->summary);
}

static void export_book(Library *library) {
    int slot;
    Book *book;

    slot = prompt_slot();
    if (slot < 0) {
        return;
    }

    book = library->books[slot];
    if (book == NULL) {
        puts("slot is empty");
        return;
    }

    puts("exporting catalog card");
    refresh_spooler_status();
    book->renderer(book);
}

static void delete_book(Library *library) {
    int slot;
    Book *book;

    slot = prompt_slot();
    if (slot < 0) {
        return;
    }
    book = library->books[slot];
    if (book == NULL) {
        puts("slot is empty");
        return;
    }

    free(book);
    library->books[slot] = NULL;
    if (library->active_count > 0) {
        library->active_count--;
    }
    puts("book removed");
}

static void print_banner(void) {
    puts("StackShelf branch catalog");
    puts("build: 2026.04");
    puts("ready for catalog work");
}

int main(void) {
    Library *library;
    int choice;

    setvbuf(stdin, NULL, _IONBF, 0);
    setvbuf(stdout, NULL, _IONBF, 0);
    setvbuf(stderr, NULL, _IONBF, 0);

    library = calloc(1, sizeof(*library));
    if (library == NULL) {
        puts("failed to initialize catalog");
        return 1;
    }

    print_banner();

    for (;;) {
        puts("");
        puts("1) add book");
        puts("2) edit summary");
        puts("3) list books");
        puts("4) view book");
        puts("5) export book");
        puts("6) delete book");
        puts("7) quit");
        printf("choice: ");

        choice = read_int();
        switch (choice) {
            case 1:
                add_book(library);
                break;
            case 2:
                edit_summary(library);
                break;
            case 3:
                list_books(library);
                break;
            case 4:
                view_book(library);
                break;
            case 5:
                export_book(library);
                break;
            case 6:
                delete_book(library);
                break;
            case 7:
                puts("bye");
                return 0;
            default:
                puts("unknown choice");
                break;
        }
    }
}